# T33 READOUT — GPU selftest boot (pre-registered 2026-12-08, BEFORE the flash)

Interpretation is fixed here, before any T33 data exists. The boot: the SAME
0208+pmk kernel as T32 (`7c108420…`, CI 47943056532), image
`out/pra-xnu-0208-1gb-gpu-selftest.img` sha256
`627a42057785cdab578b717db87090bee3a478f902d3597f2df3e33671eb0e63`,
6,041,600 B, ADT dram-size `0x40000000` verified from the payload, cmdline
558 B = the T32 510 B (0208 + `prapmk=1`, no synthetic key) PLUS
`pragpu=1 pragpu_pa=0x31000000 pragpu_selftest=1` — all 11 critical args kept.
Payload markers verified: 0208 ×1, 0202 ×1, 0207 ×1, 0205 `power key armed`
×1, **`PRAGPU: registered` ×1, `PRAGPU SELFTEST: GPU not up` ×1**.

T33 vs T32 = ONE variable: the GPU driver is enabled for the FIRST TIME (0171
is landed but has never run — ring76/77/78 carry zero PRAGPU lines).

## 0. What the selftest does (0171, read from the patch)

`prague_gpu_probe()` (gated on `pragpu=1`) registers the driver + logs
`PRAGPU: registered`; `pragpu_selftest=1` schedules a workloop task: 70 s
delay → `prague_gpu_up()` → `pg_bringup()`: requires the `pragpu_pa` arena
(0x31000000, the `/reserved-memory/graphic` carveout, outside XNU's 1 GiB RAM
window), maps the GPU registers at `0xe8970000` + the arena, reads
`SHADER_PRESENT_LO` (the FIRST GPU MMIO), powers L2 + all shader cores + tiler
via the PWRON/READY handshake, builds the page tables, logs
`PRAGPU: present: up, cores …`. Then the selftest reads GPU_ID/rev/shaders/
tiler via MMIO and runs a WRITE_VALUE job (64-bit zero over a canary) through
the client buffer/submit path → `status`/`output` → `OK`/`FAILED`.

The feasibility doc's open question (research/driver-specs/prague-gpu-feasibility.md):
does the ABL leave the G3D power domain on and `clk_g3d` running when XNU takes
over? On hi6250 both are LPM3-MCU IPC. **Risk: a powered-off block can hang
the bus** — the first MMIO read with the domain off can hang the kernel. A hang
is a VALID, DECISIVE outcome (pralog keeps everything up to the hang point;
recovery = user force-power-off → TWRP).

## 1. Near-automatic readouts — prove ONLY that the args applied, NOT causation

| readout | expected on T33 | proves |
|---|---|---|
| ring79 `PRAGPU: registered` | prints once | the driver was enabled (`pragpu=1` took) |
| payload cmdline | 558 B with the three pragpu args (verified pre-flash) | packaging correct |

## 2. The informative readouts — the branches (the readout must be able to fail)

| ring79 outcome | reading | next |
|---|---|---|
| `PRAGPU SELFTEST: GPU_ID 0x830 rev … shaders … ` + `status 0 … -> OK` | **the ABL leaves the G3D domain on + clk_g3d running; the GPU is functional at XNU boot** — the first real GPU computation in the port's history | rendering integration: `pragpuaccel=1` (IOAcceleratorES), the `sweetfb_gpu` present path, fragment clear; then GLES/Metal surfaces |
| `PRAGPU SELFTEST: GPU not up` | bring-up failed BEFORE the MMIO (the ring's printf says why: mapping failed / power handshake) — domain likely off or the arena is wrong | check the ring's failure reason; then the LPM3 IPC power/clock path |
| ring SILENT after `PRAGPU: registered` (no `PRAGPU: present:` line; boot stops flushing ~70-100 s in) | **bus hang on the first MMIO read = the G3D domain is OFF at boot** — the feasibility doc's open question answered decisively | the LPM3 IPC power/clock bring-up patch (XNU-side mailbox transport for the LPM3 MCU: get/set-rate 0x0003020A/0x0003030A devid 2, regulator enable-step 0x00030004), with all GPU MMIO gated behind a verified power state |
| `PRAGPU: present: needs pragpu_pa=…` | the arena arg didn't take — packaging error | re-check before any behavior reading |
| `buffer failed` / `mapping failed` | the arena (0x31000000) is not usable as claimed | re-derive the arena from the DTS carveout / iomem |
| GPU_ID reads 0 or garbage but no hang | the domain is partially on (registers answer but the block isn't properly powered/clocked) | the LPM3 clock path (get-rate/set-rate) before the power handshake |

## 3. User procedure (after the flash)

The phone reboots into XNU. **Wait ~3 minutes** (the selftest fires ~70-100 s
into the boot), then return to TWRP and tell me — ring79 holds the answer
either way. **If the screen freezes and stays frozen** (no lock screen after
~3 min): that is the bus-hang branch — force power off (hold power ~10-20 s),
boot into TWRP, and tell me. Do NOT wait for the lock screen (6-15 min); the
GPU selftest result does not need it.

## 4. Confounds kept visible

- `prapmk=1` stays (the real key = the user's wake control; T32-confirmed).
- `a5fb_keep_on=1`, `sweetfb_hz=1`, the touch args: all IDENTICAL to T32 —
  controlled, not confounds. The `sweetfb_hz` 1→60 slice is a SEPARATE boot
  (T34 candidate, work/PERF-BACKLOG.md) — not bundled (one variable).
- The 0205 hold/watchdog-up quirk: irrelevant here (no key presses needed for
  the selftest).
- If the boot hangs, the ring keeps everything up to the hang point (pralog
  flushes every 128 blocks) — the hang point itself is the evidence.
## 5. OUTCOME (recorded post-hoc 2026-12-08, after T33) — the branch table missed a fourth outcome

T33 produced a **kernel data abort panic inside `pg_bringup`** (user photo;
ring79's panic flush failed so the text lives only in the photo): faulting pc
symbolicated (CI kernel symtab, keepsyms=1) to `_pg_bringup+0xec`, and
`SHADER_PRESENT_LO = 0x100` with far = x8+0x100 identifies the faulting
instruction as **the first GPU register read `pg_rd(g_gpu, SHADER_PRESENT_LO)`**
on the `ml_io_map(0xe8970000, 0x4000)` mapping — non-NULL, passed the NULL
check, translation-faulted on first access. x9 = 0x31000000 = the arena local.

**Amended branch reading:** the silent-hang branch and the `GPU not up` branch
BOTH missed. The data-abort outcome sits between them: the GPU register block
is not accessible through this mapping AT ALL (page-table-level failure, not a
power-level bus abort and not a silent hang). The arena (pragpu_pa) did not
fault. The mapping MECHANISM is the prime suspect: every working device
mapping on this kernel is small or page-grained — DECON `ml_io_map(0x12860000,
0x1000)`, eMMC `ml_io_map(base, max(reg,0x1000))`, and the donor-proven
herolte Mali mapping is page-grained (`ml_io_map(pa & ~0xfffull, 0x1000)`,
0234) — while 0171 maps the whole 0x4000 GPU window in ONE call.

**T34 (the follow-up boot):** 0210 = page-grained GPU mapping (herolte style)
+ per-page telemetry (each page's map VA printed before any access, so a fault
names the page) + the DECON map VA printed for comparison. If page 0 still
faults, the mapping approach is cleared and the LPM3-IPC power/clock path
(feasibility doc §"the PRA port must either reuse whatever rate the ABL left,
speak the LPM3 IPC from XNU …") becomes the next patch. The §2 table above
stands as written at pre-registration time; this section is the post-hoc
amendment and is labeled as such.

## 6. T34 OUTCOME (recorded post-hoc 2026-12-12; ESR CORRECTED)

T34 = 0210's page-grained map (kernel `b1d303fe…`, CI 49003464596) with per-page
telemetry. The map printed all four KVAs (`0xfffffffa7f675000..78000`) and the
first read (`SHADER_PRESENT_LO` = page 0 + 0x100) STILL data-aborted: esr
`0x96000210`, far = page 0 kva + 0x100, pc = `_pg_bringup+0xe4` = the `ldr
w8, [x8]` after `add x8, x8, #0x100`.

**CORRECTION (2026-12-12): DFSC 0x10 is `FSC_SYNC_EXT_ABORT` = synchronous
external abort** (xnu-src/osfmk/arm64/proc_reg.h:1783), NOT "translation fault
level 0" - the first reading used a wrong table row, and the "level-0 is
architecturally impossible" argument built on it is void. A synchronous
external abort is the bus rejecting the access: the GPU register block does
not respond, i.e. its power/clock domain is OFF. The mapping path is not
implicated (the arena maps and reads through the same late io_submap path).
So the §5 branch reading stands after all: **the next lead is the LPM3 IPC
power/clock path**. The 0211/0212 AT diagnostics were still run for the
mapping record; they cannot turn the domain on.

## 7. T35 (0211) outcome + 0212

T35 printed the four map KVAs and four `PRAGPU DIAG:` lines, then the SAME
synchronous external abort (DFSC 0x10, corrected decode) on the first GPU read. The DIAG values were VOID:
the assembled kernel has `at s1e1r` but no `mrs PAR_EL1`/`mrs TCR_EL1` (`;`
is a comment in Apple arm64 asm; reproduced locally). What T35 did prove:
`arena[0]` read = 0xa5000024 through the same late io_submap path → the
late mapping mechanism works; the GPU page is the outlier. 0212 re-runs the
diagnostic with newline-separated asm (locally clang -S-verified).

## 8. What the corrected decode means for the GPU plan

The G3D domain is LPM3-managed on hi6250 (`clk_g3d` get/set-rate IPC 0x0003020A /
0x0003030A devid 2, `g3d` regulator enable step 0x00030004 - feasibility doc §1),
and no driver in this XNU tree speaks LPM3 (grep lpm3 over xnu-src: no source
hits). The GPU workstream therefore now needs the LPM3 mailbox transport before
any Mali register can be read. The display-fps slice (sweetfb_hz) is
independent and remains the cheap performance win.
