# T36 READOUT — sweetfb_hz 1 → 60 (pre-registered BEFORE the flash)

The display-fps slice from work/PERF-BACKLOG.md §2, deferred since 2026-12-08.
ONE variable vs T32 (the last user-confirmed interactive baseline): the
framebuffer present rate. The cmdline is T32's 510 B VERBATIM (verified byte-
identical against work/ring78-full.txt's boot-args) with only `sweetfb_hz=1` →
`sweetfb_hz=60` = 511 B.

## 0. The boot

- Kernel: 0212 (`2a12da39a39096ddef3547a9ffd63acdd0878b189489dc8784007c590fa3a36c`,
  CI 49010042295). The 0210-0212 GPU code is INERT in this boot: no `pragpu=`
  arg is in the cmdline, so `prague_gpu_probe` never runs. The display stack is
  the same 0202/0205/0207/0208 code as T32.
- Image: `out/pra-xnu-0212-1gb-fps60.img` sha256 `9c38540122a27344140b01b058db039eedd8833e84d903bc8056c23d6be49ed8`,
  6,043,648 B, `PRA_DRAM_MB=1024`, ADT
  dram-size 0x40000000, cmdline 511 B payload-verified (recorded in boots.md).
- The mechanism (FACT, code read): SweetFramebuffer.cpp:230-233 - `hz >= 60` →
  `fFlushTicks = 1`, `fMinGap = 26e6/60` ticks; at hz=1 → `fFlushTicks = 60`,
  `fMinGap = 26e6` ticks. Each present copies SWEET_FB_SWAP_REC_SIZE (~10 MB)
  into panel memory (the throttle exists because this "took the whole CPU" on
  the donor).

## 1. Near-automatic readouts (prove the args applied, NOT causation)

| readout | expected | proves |
|---|---|---|
| ring82 boot-args | `sweetfb_hz=60` present | packaging correct |
| ring82 `SWEET FB: present avg` | present-cost telemetry present (0207) | the present path ran |

## 2. The informative readouts (must be able to FAIL)

(a) **USER report** of smoothness vs the 1 Hz baseline: animations, scrolling,
    typing latency, the lock-screen wake feel.
    - PASS = noticeably smoother/more responsive.
    - FAIL = no visible change.
    - WORSE = laggier/stuttery (memcpy contention, the pre-registered falsifier).
(b) **The 0207 present-cost telemetry in ring82**: if the average present cost
    at 60 Hz eats most of the CPU budget, (a)=WORSE is explained by data, not
    vibes.
(c) Any new backlight/watchdog/panic lines, and whether the boot still reaches
    the lock screen.

## 3. Branches

| outcome | reading | next |
|---|---|---|
| smoother, present avg sane | the CPU copy at 60 Hz is affordable | keep 60; then GPU/rendering work |
| no visible change | the present rate is not what the user sees | investigate where frames are lost (backboardd vs FB) |
| laggier (falsifier HIT) | memcpy contention dominates | try 30, then 10 (the code's default) |
| panic/watchdog | 60 Hz starves the system | fall back immediately |
