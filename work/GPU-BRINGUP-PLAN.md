# GPU BRING-UP PLAN — the "make the phone faster" workstream (started 2026-12-08)

Operator directive 2026-12-08: "anyway ig lets go for GPU" (+ "remember to up
the fps of the display too" — `sweetfb_hz`, see work/PERF-BACKLOG.md; that one
is a separate, cheap slice — T34 candidate).

## 1. Current state (all FACT unless labeled)

- **0171 is LANDED** (`xnu/patches/0171-pra-gpu-consolidated.patch`, commit
  73cbaa6 — "Mali-T830 GPU bring-up (consolidated stages 1-9) + ADT gpu nodes
  + CI asserts"): `bsd/dev/prague_gpu.c` (1,663 lines) +
  `iokit/Kernel/arm/PragueGPU.cpp` (548 lines), all behind
  `ARM64_BOARD_CONFIG_PRA`. Stages: probe, WRITE_VALUE layout experiment,
  fragment clear, panfrost quirks, **GPU present + SweetFramebuffer hook**,
  PragueGPU user client + IOAcceleratorES stub, wait-asleep, recovery.
- **The driver has NEVER RUN on a boot**: `prague_gpu_probe()` is gated on the
  `pragpu` boot-arg (patch:1733 `PE_parse_boot_argn("pragpu", &enabled, …)`),
  and the bring-up (`pg_bringup`, patch:709) additionally requires
  `pragpu_pa=<hex>` (a physical arena; candidate: the `/reserved-memory/graphic`
  carveout `0x31000000..0x32A40000`, outside XNU's 1 GiB RAM window at
  0x88000000..0xC8000000) and `pragpu_fb` (default 0x5D000000 = the pra-fbcon
  ADT reg base). The T23/T29/T30/T31/T32 cmdlines carry NONE of these →
  ring76/ring77 contain ZERO `PRAGPU` lines (verified by grep). "Implemented
  but inert" (the tracker's gpu record) = literally never enabled.
- GPU registers: `PG_GPU_PA 0xe8970000` + 0x4000 (DTS `mali@E8970000`,
  GIC SPIs JOB 258 / MMU 259 / GPU 260). Panel geometry in the driver is
  1080x1920 (matches the panel).
- The selftest (`pragpu_selftest=1`, patch:2255+): 70 s delay →
  `prague_gpu_up()` (→ `pg_bringup()`) → if up: read GPU_ID/rev/shaders/tiler
  via MMIO, then a WRITE_VALUE job (64-bit zero over a canary) through the
  client buffer/submit path → `status`/`output` → `OK`/`FAILED`. If bring-up
  fails: `PRAGPU SELFTEST: GPU not up`.

## 2. The open question the feasibility doc leaves (research/driver-specs/prague-gpu-feasibility.md)

- **Does the bootloader (Huawei ABL) leave the G3D power domain on and
  `clk_g3d` running when XNU takes over?** The S-Boot claim "the G3D domain and
  clocks already come on from S-Boot" is UNVERIFIED on PRA. On hi6250 both
  `clk_g3d` and the `g3d` regulator are **LPM3-MCU IPC** calls
  (`hisi_6250_clock.dtsi:316-325`: get/set-rate-ipc-cmd 0x0003020A/0x0003030A
  devid 2; `hisi_6250_powerip.dtsi:172-178`: regulator enable-step
  0x00030004) — if the domain is OFF, XNU must speak LPM3 IPC from its own
  mailbox transport (the herolte 0265/0267 power-domain-cycle + voltage paths
  are the adaptation references, but they run on a different power controller).
- **Risk (doc §risk): "a powered-off block can hang the bus"** — the first
  MMIO read (`SHADER_PRESENT_LO` in `pg_bringup`) with the domain off can hang
  the kernel. That is precisely what the experiment below tests, and a hang is
  a VALID, DECISIVE outcome (the ring keeps everything up to the hang point;
  recovery = user force-power-off → TWRP).

## 3. The first experiment — T33 candidate: the selftest boot

**CMDLINE** = the T32 510 B (0208 + `prapmk=1`, no synthetic key) PLUS
`pragpu=1 pragpu_pa=0x31000000 pragpu_selftest=1` (exact length computed at
package time; all 11 critical args kept). Same 0208 kernel (`7c108420…`),
`PRA_DRAM_MB=1024`. One variable: the GPU is enabled for the first time.

**Pre-registered readout branches (the readout must be able to fail):**

| ring78+ outcome | reading |
|---|---|
| `PRAGPU: registered` + `PRAGPU SELFTEST: GPU_ID 0x830 rev … shaders …` + job `status 0 … -> OK` | the ABL leaves the G3D domain on + clk_g3d running; the GPU is functional at XNU boot — next: rendering integration (IOAcceleratorES via `pragpuaccel=1`, the `sweetfb_gpu` present path, fragment clear) |
| `PRAGPU SELFTEST: GPU not up` | bring-up failed before MMIO (mapping/power handshake) — the ring's failure reason decides; domain likely off → LPM3 IPC path |
| ring SILENT after the selftest is scheduled (no `PRAGPU: present:` line, boot stops flushing) | **bus hang on the first MMIO read = the domain is OFF at boot** — the doc's open question answered decisively; next: LPM3 IPC power/clock bring-up from XNU (the hard path), with the GPU MMIO gated behind a verified power state |
| `PRAGPU: present: needs pragpu_pa=…` | the arena arg didn't take — packaging error, re-check before any behavior reading |

Near-automatic (proves only that the args applied): `PRAGPU: registered` once.
Informative: the GPU_ID read + the WRITE_VALUE job result (the first real GPU
computation in the port's history) — or the hang.

**Dependencies**: the T32 record must complete FIRST (ring78 + the user's real-key
observation + boots.md/tracker) — one boot, one verdict. The phone must be in
TWRP to pull ring78 and to flash.

## 4. After T33 (decision tree)

- **GPU up + job OK** → rendering integration: `pragpuaccel=1` (IOAcceleratorES
  registration), the SweetFramebuffer present hook (`sweetfb_gpu`), the stage-3
  fragment clear; then GLES/Metal surface tests. The `sweetfb_hz=60` display
  slice (PERF-BACKLOG) rides along or follows as its own boot.
- **GPU not up / hang** → LPM3 IPC power/clock bring-up patch (the 0171
  feasibility doc §"the PRA port must either reuse whatever rate the ABL left,
  speak the LPM3 IPC from XNU … or program … at bootloader-set rates before
  programming any clock"): XNU-side mailbox transport for the LPM3 MCU,
  get-rate/set-rate + regulator enable, then re-run the selftest boot.
- Either way: record ring + tracev3 per boot, boots.md + tracker, one variable
  per boot.

## 5. Status

- 2026-12-08: plan written. T32 (real-key test) flashed 12:32 UTC, outcome
  pending user observation; ring78 + T32 record gate the T33 flash.
- The T33 image is NOT packaged yet (deliberate: package after the T32 record,
  so the base is confirmed).