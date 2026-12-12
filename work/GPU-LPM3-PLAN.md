# GPU LPM3 power/clock plan (2026-12-12)

## 0. Where we are

T33/T34/T35 all abort on the FIRST GPU register read. The ESR is
`0x96000210`: DFSC 0x10 = `FSC_SYNC_EXT_ABORT` = **synchronous external abort**
(xnu-src/osfmk/arm64/proc_reg.h:1783), i.e. the bus rejects the access because
the **G3D power/clock domain is off**. The mapping is fine (the arena reads
through the same late io_submap path: T35 `arena[0] 0xa5000024`). 0212's AT
diagnostic can only confirm the PTE; it cannot turn the domain on.

## 1. The vendor source IS available

`/home/kamion008/Ai/huawei/hi6250-kernel` is a FULL hi6250 kernel git repo with
a sparse checkout (only arch/ on disk). Read any file with
`git -C <repo> show HEAD:<path>` (no checkout needed, no disk cost).
Files of record:

- `drivers/hisi/mailbox/hisi_mailbox/hisi_mailbox_dev.c` - the HiIPCV230 driver
- `drivers/hisi/mailbox/hisi_mailbox/hisi_rproc.c` - the rproc send layer
- `drivers/clk/hisi/clk-hi3xxx.c` - the xfreq clock (LPM3 get/set-rate)
- `drivers/clk/hisi/hisi-clk-mailbox.c` - the clock→mailbox glue
- `include/linux/hisi/hisi_mailbox.h`, `include/linux/hisi/hisi_rproc.h`
- `arch/arm64/boot/dts/auto-generate/config/hi6250/hisi_6250_ipc.dtsi` -
  mailbox base + allocation table
- `.../hisi_6250_powerip.dtsi` (g3d), `.../hisi_6250_clock.dtsi` (clk_g3d)

(The Lineage kernel the operator remembered is NOT on this disk: searched
/home, /mnt, /opt, /srv. The vendor git tree covers the same drivers.)

## 2. The mailbox hardware (FACT, from hisi_mailbox_dev.c:29-55)

- Base **0xe896b000** (0x1000), compatible `hisilicon,HiIPCV230`,
  `unlock_key = 0x1ACCE551` (DTS hisi_6250_ipc.dtsi).
- Per-channel block: `ch * 0x40` + SOURCE 0x00, DST 0x04, DCLR 0x08,
  DSTATUS 0x0c, MODE 0x10, IMASK 0x14, ICLR 0x18, SEND 0x1c,
  DATA[i] 0x20 + 4*i (8 words).
- Lock register 0xA00: write the unlock key; poll until it reads 0.
- MODE bits: IDLE (1<<4), SOURCE (1<<5), DESTINATION (1<<6), ACK (1<<7);
  bit 0 = automatic ack.
- Channel allocation (DTS table): **mailbox-13 = CLOCK** (src GIC_1 = 0,
  dst LPM3 = 3), **mailbox-14 = IP_REGULATOR** (src GIC_2 = 1, dst LPM3 = 3).

## 3. The LPM3 messages (FACT, DTS + clk-hi3xxx.c:1846)

Messages are 2 words (`LPM3_CMD_LEN`), sent over the channel:

| action | channel | word 0 | word 1 |
|---|---|---|---|
| g3d regulator ENABLE | 14 | 0x00030004 | 0x00 |
| g3d regulator DISABLE | 14 | 0x00030104 | 0x00 |
| clk_g3d SET RATE | 13 | 0x0003030A | rate in MHz |
| clk_g3d GET RATE | 13 | 0x0003020A | 0x00 |

(clk-hi3xxx.c `set_rate`: `set_rate_cmd[1] = rate/1000000`.) The OPP table
(hisi_6250_gpu.dtsi): 120..900 MHz - start LOW (120 MHz, 696 mV) and only
raise later.

## 4. The send sequence (FACT, hisi_mdev_send_msg/hw_send:558-726)

1. Unlock: `writel(key, base+0xA00)`; poll `readl(base+0xA00) == 0`.
2. Occupy ch: poll `MODE(ch) & IDLE`; `SOURCE(ch) = 1<<src`; verify the bit
   reads back.
3. Send: `IMASK(ch) = 0`; `IMASK(ch) = 1<<dst` (auto-ack) or src|dst;
   `DST(ch) = 1<<dst`; `MODE(ch) = 1` (automatic ack); write data words to
   DATA(ch, i); `SEND(ch) = 1<<src`.
4. The remote ACK can be polled in MODE(ch) & ACK (no interrupt needed).
5. Release: DCLR/ICLR + `MODE = IDLE` (hisi_mdev_release:727) - read it
   before coding.

## 5. The patch (0213, next)

Minimal sender in `prague_gpu.c`, run once from `pg_bringup` BEFORE the first
MMIO read (only when `pragpu=1`):
`pg_lpm3_init()` → map 0xe896b000 → unlock → send enable to ch 14 →
send set-rate 120 MHz to ch 13 → poll ACKs → then the existing read.

Readout (must be able to fail):
- `PRAGPU: lpm3 unlock ok`, `ch14 sent ack`, `ch13 sent ack` = transport works.
- Then `SHADER_PRESENT_LO` answers (nonzero) = the domain was the only
  blocker → continue the bring-up.
- Still an external abort = the LPM3 enable alone is not enough (voltage?
  another gate, e.g. `gt_clk_g3d`), read the next reason.
- A hang after sending = wrong message/register - the phone needs a power
  cycle; keep the offsets behind a boot arg if that repeats.
