# CLAIM: 0205 — the REAL power button (hi6555c PMIC PONKEY)

Session 2026-11-28. Patch: `xnu/patches/0205-pra-pmic-power-key.patch`
(commit `92545b6`, fix `b4e5e9e`). CI: run 46171817761 (green — the run that
carried both the 0204 and 0205 fixes). Booted: T25 `out/pra-xnu-0205-1gb-
keyless-pmk.img` (cmdline `sweetfb_hz=1 ... prapmk=1`), then T26 the same
kernel with `sweetfb_hz=10` (`out/pra-xnu-0205-1gb-pmk-fb10.img`, sha256
`b8d3caa27e7d9fe2a133899901e7f0cd41638d88e2710d500021eedbfd2eae3a`).
Rings: `work/ring71` (sha `3b474644a57192260047bff62a4cc8cae367b03c1504b5d411e2aeb6a69876e2`),
`work/ring72` (sha `9b646fd243d53af508917acaeaa48282b4ca84dc24f2fd6ac4f009878f5680af`).

K1 (VERIFIED, device DTB read in TWRP 2026-11-28): THE BUTTON IS PMIC, NOT
GPIO. `/proc/bus/input/devices` shows `hisi_gpio_key` advertising only
VOLUMEUP/VOLUMEDOWN; the device carrying KEY_POWER is `hisi_on`, phys
`fff34000.pmic/fff34000.pmic:ponkey@b1/input/input1`. The node `ponkey@b1`
is compatible `hisilicon,hisi-powerkey` with `interrupts = <7 0> <6 0>
<5 0> <4 0>` named `down`, `up`, `hold 1s`, `hold 6s` — so in bank 0 bit 7
is the press and bit 6 the release; bits 5/4 are the holds. `pmic@FFF34000`
declares `hisilicon,hisi-pmic-irq-addr = <0x1b0 0x2>` and `-irq-num = 16`.
Bank 1 (0x1b2) belongs to `pmic_rtc` and is never touched.

K2 (VERIFIED at runtime): the PMIC register window uses offset = reg << 2
(the 0184 convention, verified for the rails: LDO4 0x19 -> 0x64, LDO17
0x42 -> 0x108), so bank-0 status 0x1b0 sits at **0x6c0**. The ring proves
the read path: ring71 line 28 `PRA pmk: power key armed (stale=0x40)`.

K3 (VERIFIED, ring71 + ring72): the existing 10 ms touch worker polls 0x6c0
every 5th tick (50 ms), before and independent of the touch pads, consumes
newly latched flags with write-1-clear, and injects `kHIDUsage_Csmr_Power`
through the 0198 `sweet_hid_key()` entry. ring71 contains **20**
`PRA pmk: power key down` lines (the user pressed the button repeatedly);
ring72 has `armed (stale=0x40)` then down/up pairs at lines 1972/1976,
2491/2493, 2802/2808.

K4 (VERIFIED, user report on T25): "ok so it worked" — the physical button
drives the display from the kernel; no synthetic prapowerkey is needed.

K5 (OPEN): the hold-1s / hold-6s bits (5/4) are NOT decoded — a long press
is delivered as press+release, so a power menu (if iOS wants one) will not
see a hold. Also, 0205 proves the button reaches SweetHID; it does not by
itself prove the digitizer re-arms after the wake (that is 0203's
display-state path, still unverified after the T26 geometry work).

K6 (NOTE): the bootloader leaves the release bit latched at boot
(stale=0x40). `b4e5e9e` consumes latched flags once when arming; without
that fix the first real press can be swallowed by the stale release.
