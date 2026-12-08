# T31 READOUT — 0208 KEYLESS boot (pre-registered 2026-12-08, BEFORE the flash)

Interpretation is fixed here, before any T31 data exists. The boot: the SAME
0208 kernel as T30 (`7c108420…`, CI 47943056532) packaged at the proven
1024 MiB window (`PRA_DRAM_MB=1024`), image
`out/pra-xnu-0208-1gb-keyless.img` sha256
`60209b02bc35e7a4915de7d9c558ac67d55fe92b7f2d66f07a3b0be90d1246ac`, 6,041,600 B,
ADT dram-size `0x40000000` verified from the payload. CMDLINE = the 532 B T23
cmdline VERBATIM minus `prapowerkey=900 prakeyevery=30` → **501 B**, all 11
critical args present, NO `prapmk=1` (kept missing — one variable at a time;
adding it would hand the user a physical wake source and confound the test).

T31 vs T30 = ONE variable: the synthetic power-key crutch is removed.

## 0. What the T30 decode says (the prediction basis)

From harvest-2026-12-08 (T30, boot#47 `da44092a…`, 444,042 records):

- The gate is the USERLAND DISPLAY STATE, not the kernel FB and not
  `digitizerEnabled` per se: all 151 `ignoring touch event ((backlight dim/off))`
  drops sit in display-OFF stretches; all 105 delivered touch transitions sit in
  display-ON stretches; `digitizerEnabled` tracks `displayState` 1:1 all boot.
- SpringBoard asserts score-4108 `digitizerEnabled: NO, displayState: off`
  (reasons `SB + boot`, `backlight-off`, `idle timer`, `pocketTouches`) with
  `digitizerMode: tapToWake` + `multitouchHostStateKeys: (WakeOnTap…)`.
- The only wake sources observed in T30: LockButton (the synthetic power key —
  ON@873.39/990.28/1110.68, OFF@930.11/1050.61/1170.93) and
  NotificationDeviceWake (score 6, notification-driven).
- Boot itself gives userland display cycles (powerreq n=1 ON@295.84, n=2
  OFF@351.83, n=3 ON@518.97, n=4 OFF@608.29 — all PRE-key in T30) and SpringBoard
  latches OFF@366.50 (`SB + boot` → `backlight-off`). The idle latch needs no
  key: it fired in T30 between keys (609.87–869.8 OFF gap).
- The tap-to-wake handshake never starts: ZERO host-state keyvalue pushes in
  ring76 (TouchDetectionMode only), as T23 — so a touch during display-off has
  no wake path; backboardd latches `SuppressTouches` for our service
  (600.18, reason `backlight dim/off`) and ignores everything after.

## 1. Pre-registered prediction (INFERENCE, high confidence)

**Keyless, touch works ONLY inside the early-boot ON windows (~2 min total over
the boot: two ~60 s cycles in T30), then the gate latches closed and stays
closed — no wake source exists.** The user gets a short window after boot to
swipe; after the first idle/blank latch, taps do nothing. This CONFIRMS the
crutch is mandatory until the wake path is fixed (candidate (iii)).

## 2. Near-automatic readouts — prove ONLY that the change applied, NOT causation

| readout | expected on T31 | proves |
|---|---|---|
| ring77 `SWEET HID: powerkey` lines | **0** (no `prapowerkey` arg → nothing arms; the 0200 arm line also gone) | the crutch is really removed |
| ring77 `powerreq` lines | boot-time cycles only (n=1..4-class), NO key-driven toggles | same |
| payload cmdline | 501 B, no `prapowerkey`/`prakeyevery` (verified pre-flash) | packaging correct |
| `ignoring subevent` drops | ~0 (0208 guard removal — T30: 0) | 0208 still applied |

## 3. The ONLY informative signal — user behavior + the wake-source census

- **(a) Swipe/tap in the boot window**: does touch work at all keyless, and for
  how long? (User report; the trace's touch-vs-mode overlay times it.)
- **(b) After the first latch**: is touch dead? (User report + ring77/tracev3:
  backlight ignores with no following wake.)
- **(c) Wake-source census (the (iii)-design input)**: ring77/tracev3 must show
  ZERO LockButton wakes (no keys) — count NotificationDeviceWake records. Any
  wake source that fires WITHOUT a key is a candidate lever for (iii).
- **(d) Backlight drops**: persist (>0, user-activity dependent). A collapse to 0
  with the gate open would mean the keyless boot never blanks — investigate,
  that would CONTRADICT §1 and re-open the direction.

## 4. Falsifier branches (the readout must be able to fail)

| T31 outcome | reading |
|---|---|
| touch DEAD after the boot window (predicted) | the gate is a hard boot-time latch; the crutch is mandatory until (iii) lands; T31's wake census feeds (iii) |
| touch CONTINUOUS keyless (user: taps react, home reachable, never gated) | the prediction FAILS — the gate was key-DRIVEN, not idle-driven; the deliverable (keyless 0208) may already work; re-verify continuity before claiming the goal |
| touch works in a LONG boot window then dies | partial: the idle latch timing is longer keyless; still gated → (iii) |
| ring77 still carries `powerkey` lines | packaging error — the cmdline did not take; investigate before any behavior reading |

## 5. Confounds kept visible

- No `prapmk=1`: the real power button is unresponsive (T29 INFERENCE — missing
  arg). The user has NO button interaction this boot — by design (a physical
  wake source would confound the census). Returning to TWRP is the user's
  usual physical procedure.
- `a5fb_keep_on=1` stays: the T30 decode located the gate upstream of FB power,
  so dropping it is candidate (ii) — a SEPARATE experiment, not bundled here.
- The boot-window prediction rests on T30's powerreq n=1..4 timing; a keyless
  boot's boot-time cycles may differ (UNKNOWN until ring77).

## 6. After T31 — ring + decode (HANDOFF_2026-12-08 §6)

Pull ring77 (`cmp` vs ring76 first), harvest userdata to a FRESH /home dir,
extract + delete raw, rebuild the logarchive, decode: the wake census + the
touch-vs-mode overlay + the latch timing. Map the UUID into
`work/decode-2026-12-07/UUID-T-MAPPING.md` §1. Record boots.md + tracker.
Then: (iii) design from the census — the smallest patch targeting the dead
tap-to-wake handshake (the advertisement currently lacks the WakeOn* keys;
whether that is what pulls the push is UNKNOWN and testable).