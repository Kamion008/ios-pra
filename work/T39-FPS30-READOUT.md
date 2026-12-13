# T39 READOUT — sweetfb_hz 60 → 30 + sweetfbtime=1 (pre-registered BEFORE the flash)

The pre-registered T36 fallback (HANDOFF_2026-12-13 §4.1; work/PERF-BACKLOG.md §2).
Status 2026-12-13: **PLANNED, NOT FLASHED** — the PRA was not attached when this
was written (`adb devices -l` listed only the Pixel, which is never touched).
The image is packaged and verified; only the physical step is missing.

## 0. The boot

- Kernel: 0212 `738a91a8d40778020b0202ee9fd309a38c47a2ccd39592e5ed146f866b44da7c`
  (CI 49010042295) — the T36 kernel, SHA256SUMS verified again.
  The GPU code is INERT: no `pragpu=` arg in the cmdline.
- Image: `out/pra-xnu-0212-1gb-fps30.img`
  sha256 `0ed9a7b54d6dcf92ba13939d49639c53858701508c736d2bf45a318771b577c7`,
  6,043,648 B, `PRA_DRAM_MB=1024`, ADT dram-base `0x88000000`,
  dram-size raw `0000004000000000` → `0x40000000` (1024 MiB), cmdline 525 B
  payload-verified.
- Cmdline: T32's 510 B VERBATIM (work/ring78-full.txt boot-args) with
  `sweetfb_hz=1` → `sweetfb_hz=30` and ` sweetfbtime=1` appended = 525 B
  (python: `len()` printed 525; the package script read 525 B back from the
  image and passed the 11-arg gate).
  ONE variable vs T36: 60 → 30. The `sweetfbtime=1` arg is the 0207 telemetry
  switch (it only times present() and prints every 100th call) — it does not
  change the present rate.
- Mechanism (FACT, code read, 0207 patch): at 30 Hz `fFlushTicks = 60/30 = 2`
  and `fMinGap = 1,920,000/30 = 64,000` timebase ticks (1.92 MHz timebase).
  At 60 Hz both are half that; at 1 Hz `fFlushTicks = 60`, `fMinGap = 1,920,000`.
  Each present copies SWEET_FB_SWAP_REC_SIZE (~10 MB) into panel memory.

## 1. Near-automatic readouts (prove the args applied, NOT causation)

| readout | expected | proves |
|---|---|---|
| ring boot-args | `sweetfb_hz=30` and `sweetfbtime=1` present | packaging correct |
| ring `SWEET FB: present avg` | a `present avg N us over M, last K us` line | the 0207 telemetry ran (first boot ever with it) |
| ring `SWEET FB: display on` | present, no panic | the display path ran |

## 2. The informative readout (the actual question)

User smoothness at 30 Hz compared with BOTH controls: 1 Hz (T32 baseline) and
60 Hz (T36: "a bit smoother on the lock screen, a bit laggier after"). Plus the
objective per-present cost from the telemetry: `avg_us × rate` is the CPU share
the present memcpy takes (30 Hz → avg × 30; 60 Hz → avg × 60).

## 3. Pre-registered branches (mutually exclusive; each can fail)

- **PASS**: user says smoother than 1 Hz and NOT laggier than 60 after the lock
  screen → keep 30 Hz; the rate tuning ends here.
- **FLAT**: ≈ the 1 Hz feel → the panel rate is not the lever; stop rate tuning
  and read the present-cost number instead.
- **WORSE**: laggier than 1 Hz → the memcpy contention dominates even at 30 →
  next 10 Hz, or revert to 1 Hz.
- **FAULT**: panic / black screen / visible artifacts → revert to 1 Hz and pull
  the ring first.

Falsifier for the "60 Hz wins when light, loses when busy" reading (T36): if at
30 Hz the user reports NO lag after the lock screen AND the present avg is not
lower than 60's, then the T36 lag was not the present rate but userland load →
the rate hypothesis is refuted as the explanation.

## 4. Stop conditions

After the flash the phone reboots into XNU and is UNOBSERVABLE → stop and ask
the user (wait ~3 min → TWRP; a frozen screen is the FAULT branch: force power
off → TWRP).

Exact command once the PRA is attached and `PRA_SERIAL` is set:

```sh
PRA_SERIAL=<serial> bash tools/pra_flash_skip.sh out/pra-xnu-0212-1gb-fps30.img
```

(battery ≥25% gate; the standing approval in HANDOFF §7 exists, but the
script's gate still refuses under 25% unless the operator force-approves.)
