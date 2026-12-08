# T32 READOUT — 0208 + REAL power key (pre-registered 2026-12-08, BEFORE the build/flash)

Interpretation is fixed here, before any T32 data exists. The boot: the SAME
0208 kernel as T30/T31 (`7c108420…`, CI 47943056532), packaged at the proven
1024 MiB window (`PRA_DRAM_MB=1024`), image
`out/pra-xnu-0208-1gb-realkey.img` (sha recorded in boots.md BEFORE the flash).
CMDLINE = the T31 keyless 501 B cmdline (T23 verbatim minus
`prapowerkey=900 prakeyevery=30`) PLUS `prapmk=1` → **510 B**, all 11 critical
args, synthetic key system fully removed, the REAL power button enabled.

T32 vs T31 = ONE variable: the wake source. T31 had NO wake source (touch dead
— the pre-registered dead branch HIT, ring77: powerkey lines 0, 20 touches
received-but-ignored, userland up). T32 gives the system back a wake source the
USER controls: the physical button (0205 PMIC PONKEY → SweetHIDButtons 0x30 →
the same LockButton path the synthetic key drove in T30).

## 0. What is already proven (the prediction basis)

- **T25 (FACT)**: the real power button registers through 0205 — ring71
  `PRA pmk: power key armed (stale=0x40)` + 20 `PRA pmk: power key down`
  lines; user: "ok so it worked". T27 (FACT, ring73): 3 physical presses
  logged (with the known hold-bit/watchdog-up quirk: one release was
  watchdog-injected).
- **T30 (FACT)**: a 0x30 press through SweetHIDButtons produces the LockButton
  wake — `digitizerEnabled: YES` + `display: on` within ~0.2-3.3 s of the
  press, and touch is DELIVERED in that window (home reached).
- **T31 (FACT)**: no wake source → touch dead from the first interactive
  moment (the boot-time ON windows precede the lock-screen render).
- **INFERENCE (high confidence)**: the pmk driver feeds the SAME 0x30 usage
  through the SAME SweetHIDButtons service as the synthetic key (that is what
  0205 was built to do — T25's presses entered the key path), so a real press
  produces the same LockButton wake. UNTESTED: no boot has ever combined the
  real button with 0208's unblocked delivery. That combination IS T32.

## 1. Pre-registered prediction

**A physical power press wakes the device (LockButton → digitizerEnabled YES +
display on), and touch then WORKS continuously inside the awake window — the
user controls the toggle (press once → on; press again → off; no automatic
30 s re-press killing it, because the synthetic pair system is gone). Swipe
from the bottom edge unlocks / home reachable, as T30.** The display still
sleeps on the idle timer (~1 min) and touch still dies in the sleep window —
that is normal phone behavior (wake = the power button); tap-to-wake remains
dead (the (iii) handshake), so the power button is the ONLY wake.

## 2. Near-automatic readouts — prove ONLY that the pieces applied, NOT causation

| readout | expected on T32 | proves |
|---|---|---|
| ring78 `PRA pmk: power key armed` | prints (0205 live with `prapmk=1`) | the real key is enabled |
| ring78 `PRA pmk: power key down` per physical press | 1+ lines | the button reaches the kernel |
| payload cmdline | 510 B with `prapmk=1`, no `prapowerkey`/`prakeyevery` (verified pre-flash) | packaging correct |
| ring78 `SWEET HID: powerkey` lines | **0** (the synthetic system is gone) | one variable: the real key only |
| `ignoring subevent` drops (decode) | ~0 (0208 guard — T30/T31: 0) | 0208 still applied |

## 3. The ONLY informative signal — user behavior after a PHYSICAL press

- **(a)** press the real power button → does the screen react / does touch come
  alive? (user report — the decisive signal)
- **(b)** with touch alive: does a bottom-edge swipe unlock / reach home?
- **(c)** is touch CONTINUOUS while the display is on (no automatic death —
  the T30 "stopped when pressed again" was the synthetic timer, gone here)?
- **(d)** press again → display off → touch dead → press again → alive? (the
  expected toggle; each press is user-controlled)

## 4. Falsifier branches (the readout must be able to fail)

| T32 outcome | reading |
|---|---|
| press wakes + touch works + continuous in-window | THE REAL KEY FIXES USABILITY — the wake gate becomes a known limitation (no tap-to-wake; power-button wake = normal phone behavior); next workstream = performance/GPU per the operator; (iii) stays as the enhancement (T31 census feeds it) |
| press wakes (screen reacts) but touch still dead | the real 0x30 does NOT drive the same LockButton path as the synthetic one (pmk event shape/registration differs — ring78's pmk lines vs the keyvalue/powerreq lines decide); (iii) becomes mandatory again |
| press does nothing (no ring78 pmk lines / no screen reaction) | 0205 pmk regressed on the 0208 stack or the button path is broken; ring78 decides (armed line absent vs present-but-unhandled) |
| boot never comes up (no fresh ring) | packaging/pmk conflict — investigate before any behavior reading |

## 5. Confounds kept visible

- `a5fb_keep_on=1` stays (controlled since T29; the T30 decode put the gate
  upstream of FB power, so it cannot mask a pmk wake).
- `pratouchselftest=1` stays (T31's selftest pair is harmless fingerprint —
  keep one variable).
- The 0205 hold-bit/watchdog-up quirk (T27/ring73: one release
  watchdog-injected) is known and NOT fixed here — if the toggle misbehaves,
  check ring78's up-lines before blaming the wake path.
- No `prapowerkey`/`prakeyevery`: the synthetic crutch is fully removed — if
  touch works, it works on the REAL button only.

## 6. After T32 — ring + decode (HANDOFF_2026-12-08 §6)

Pull ring78 (`cmp` vs ring77 first), harvest userdata to a FRESH /home dir
(OR the selective harvest tool once the subagent's design is validated — the
operator wants the 14 GB tax gone), extract + delete raw, decode: the pmk
press times vs the mode flips vs the delivered touches, the backlight-drop
count, the wake census. Map the UUID into
`work/decode-2026-12-07/UUID-T-MAPPING.md` §1. Record boots.md + tracker.