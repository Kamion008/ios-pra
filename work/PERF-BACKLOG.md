# PERF BACKLOG — the "make the phone faster" workstream (operator-directed 2026-12-08)

Operator instruction (2026-12-08, verbatim): "OH remember to up the fps of the
display too!" — in the context of moving to performance once T32 (0208 + real
power key) confirms touch works via the physical button.

## 1. The display-fps lever: `sweetfb_hz` (FACT — code read 2026-12-08)

`xnu-src/iokit/Kernel/arm/SweetFramebuffer.cpp`:

- `:230-233` — `uint32_t hz = 10; PE_parse_boot_argn("sweetfb_hz", &hz, …);
  fFlushTicks = (hz == 0 || hz >= 60) ? 1 : 60 / hz;
  fMinGap = 26000000ULL / (hz == 0 ? 60 : hz);  /* 26 MHz timebase */`
- `:363-370` (comment) — "A swap only records the frame: copying 10 MB into the
  panel on every swap (backboardd presents at 60 Hz) took the whole CPU. The
  vsync timer shows the latest frame every fFlushTicks ticks (boot-arg
  sweetfb_hz, default 10 Hz)."
- `swap()` copies `SWEET_FB_SWAP_REC_SIZE` (~10 MB = 1080×1920×4 ≈ 8.3 MiB)
  per present, gated by `fMinGap` and `!fPowerOff`.

Consequences:
- **backboardd/userland already presents at 60 Hz** — the FB just doesn't show
  it. The current cmdline runs `sweetfb_hz=1` → the panel updates at ~**1 Hz**
  (T23/T29/T30/T31/T32 all inherited hz=1; T26/T27 ran hz=10). A 1 Hz present
  is a large part of the "frozen/sluggish" feel even when userland renders fine.
- The code's ceiling is **60 Hz**: `hz == 0 || hz >= 60` → `fFlushTicks = 1` and
  `fMinGap = 26e6/60` ticks ≈ 1/60 s at the 26 MHz timebase.
- The throttle exists because a ~10 MB memcpy per present is CPU-heavy on this
  board (the donor comment: "took the whole CPU" at 60 Hz presents on the
  donor). At 60 Hz: ~500 MB/s sustained memcpy on 4× Cortex-A53, CPU-rendered
  UI (no GPU — gles/metal broken). T26 ran hz=10 without incident (83 MB/s).
  UNKNOWN: whether 60 Hz is affordable on PRA alongside userland — that is the
  empirical question, and the readout must be able to fail (60 could be SLOWER
  than 10 via memcpy contention).

## 2. Plan (after the T32 verification cycle)

- **T33 = the T32 cmdline + `sweetfb_hz=60`** (cmdline-only change — same
  0208 kernel, no CI, no patch; one variable: the display rate). Pre-register
  the readout BEFORE the flash (boots.md row + a READOUT doc, per the house
  style): informative = smoothness (user report: animations/scrolling vs 1 Hz),
  swap counts, whether the UI becomes responsive-feeling; near-automatic = the
  ring shows the new hz in the boot-args; falsifier = 60 Hz present makes the
  boot slower/laggier (memcpy contention) → fall back to 30, then 10.
- **Companion workstream: PragueGPU (Mali-T830 MP2)** — the tracker's gpu
  record: driver implemented but INERT; G3D is LPM3-IPC power-managed, so
  power/clock must be established before MMIO; never confirmed on the phone.
  gles/metal = broken (CPU rendering only). Real sustained 60 fps compositing
  needs the GPU; `sweetfb_hz` is the cheap first slice of the same workstream.

## 3. Status

- Recorded 2026-12-08 (operator instruction). T32 (real-key test) flashed
  12:32 UTC, outcome pending user observation. T33 design waits for the T32
  verification cycle (ring78 + harvest + decode + tracker) per the operator
  rules — no performance build before the T32 record is complete.