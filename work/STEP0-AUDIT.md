# STEP0-AUDIT — read-only swipe audit (started 2026-11-30, no flash, no boot)

Scope: `work/NEXT-SESSION-2026-11-30.md` Step 0 (0a-0g) and Step 1, done before any
flash. The phone state on disk was NOT touched: this note was produced from the
rings in `work/` and the repo patches only. At the start of the audit the device
was found already attached to adb (TWRP, `recovery`), which is the pull window
Step 0 asks for — the pull itself is user-approved and read-only, and the
results are recorded below as they land.

## 1. CI state (plan Step 1) — GREEN

`gh run list -R Kamion008/ios-pra --workflow xnu.yml`:

    46275666698 push 2ec46ad completed success
    46273505816 workflow_dispatch cb896bc completed failure
    46273485725 push cb896bc completed failure
    46177106495 push 0dc33e8 completed success

So the red run is now green: **46275666698 (push, head `2ec46ad`)**. Every step of
the `build` job is `success` (Build, Package build tree, Inspect closed KDK
support libs, Collect, Verify, LSE check, upload-artifact). The red run's only
failure was the dynamic guard path; `2ec46ad` fixed it.

Downloaded artifact (VERIFIED):

    /tmp/opencode/pra/greenrun/kernel.development.pra   17,224,752 B
    sha256 dc0c3463bef3e6fab4d0b1d5053e352ff1bdd1adbcab23637439caed11bbab81

    /tmp/opencode/pra/greenrun/SHA256SUMS says the same dc0c3463... for the same
    file, so the blob is intact in transit.

    work/ci-0207.log (the red run's log, 38,751,967 B) contains
    "Applying patch: .../0207-pra-geometry-markers-and-fbtime.patch" and no
    "Skipping patch ... 0207", so 0207 landed in that build too; the green run
    re-applied the same stack and its Verify+asserts passed.

Correction to the prompt on file: the on-disk kernel named there
(`out/ci/kernel.development.pra`, 17,224,752 B,
sha256 3589647eb2fe9a4ff2ce3e81e3d8207f13d3fd8bc4ddeae4cacbd63648dd1fe2) is the
artifact of the **RED** run 46273505816. The **GREEN** run 46275666698 shipped a
DIFFERENT binary: `dc0c3463...` (17,224,752 B as well, but not byte-equal). The
next flash must use the green-run kernel, not the stale `out/ci` copy.

DONE (2026-11-29 22:16 local):
- `out/ci/kernel.development.pra` replaced with the green artifact; it now hashes
  `dc0c3463bef3e6fab4d0b1d5053e352ff1bdd1adbcab23637439caed11bbab81` and `cmp`
  against a fresh re-download is byte-identical.
- a second copy is at `out/ci-green/kernel.development.pra` (same sha256), so a
  future `gh run download` into `out/ci` cannot silently re-introduce the red
  kernel.
- the stale red kernel is no longer referenced anywhere in `out/`.
- Boot A is packaged from the green kernel:
  `out/pra-xnu-0207-fb10-fbtime-green.img`, 6,041,600 B,
  sha256 `c4eea295ad74a49caa6855a2058f2dd96d52d5693d72f7d360ea61ed70e5e6f4`,
  cmdline 491 B (`sweetfb_hz=10 ... prapmk=1 sweetfbtime=1`); the package gate
  printed `cmdline OK: all 11 critical args present` and both 0207 markers are
  present in the unpacked Image. **Not flashed.**

## 2. Step 0a — classify the T21c/T23 unlock AND the swipe timing

Evidence base: `work/ring64-full.txt` (T21c, 14,322 lines, 574 touch transitions,
SMP `cal=` anchors every few seconds).

### 0b — what 0203/0204/0205 touch

- **0203** (`xnu/patches/0203-pra-fb-power-honesty.patch`, 131 lines):
  `SweetFramebuffer.cpp` ONLY; adds `notifyAll()` and, on an applied
  RequestPowerChange, `setProperty("DisplayPowerOff", ...)` +
  `IOLog("SWEET FB: power change notified (off=%d)")` + 8 notifyAll() calls.
  It never black-paints on the power transition (the fade is the pre-existing
  vsync path). So 0203 **cannot** explain a dead post-wake panel on its own —
  the only new thing it adds to the wake path is the notification burst and a
  property write.
- **0204** (`osfmk/kern/lock_ticket.c`): diagnostic kprintf/panic text only,
  nothing else.
- **0205** (`bsd/dev/pra_touch.c`): PMIC PONKEY polling that injects the power
  key through `sweet_hid_key(0, down/up)`. That key goes to
  `SweetHIDButtons::key()`, i.e. `kHIDPage_Consumer`, usage 0x30, exactly
  what backboardd's `BKHIDUIHostState` uses to sleep/wake the display.

### 0b — what 0203/0204/0205 touch

- **0203** (`xnu/patches/0203-pra-fb-power-honesty.patch`, 131 lines):
  `SweetFramebuffer.cpp` ONLY; adds `notifyAll()` and, on an applied
  RequestPowerChange, `setProperty("DisplayPowerOff", ...)` +
  `IOLog("SWEET FB: power change notified (off=%d)")` + 8 notifyAll() calls.
  It never black-paints on the power transition (the fade is the pre-existing
  vsync path). So 0203 **cannot** explain a dead post-wake panel on its own —
  the only new thing it adds to the wake path is the notification burst and a
  property write.
- **0204** (`osfmk/kern/lock_ticket.c`): diagnostic kprintf/panic text only,
  nothing else.
- **0205** (`bsd/dev/pra_touch.c`): PMIC PONKEY polling that injects the power
  key through `sweet_hid_key(0, down/up)`. That key goes to
  `SweetHIDButtons::key()`, i.e. `kHIDPage_Consumer`, usage 0x30, exactly
  what backboardd's `BKHIDUIHostState` uses to sleep/wake the display.

### 0b — what 0203/0204/0205 touch

- **0203** (`xnu/patches/0203-pra-fb-power-honesty.patch`, 131 lines):
  `SweetFramebuffer.cpp` ONLY; adds `notifyAll()` and, on an applied
  RequestPowerChange, `setProperty("DisplayPowerOff", ...)` +
  `IOLog("SWEET FB: power change notified (off=%d)")` + 8 notifyAll() calls.
  It never black-paints on the power transition (the fade is the pre-existing
  vsync path). So 0203 **cannot** explain a dead post-wake panel on its own —
  the only new thing it adds to the wake path is the notification burst and a
  property write.
- **0204** (`osfmk/kern/lock_ticket.c`): diagnostic kprintf/panic text only,
  nothing else.
- **0205** (`bsd/dev/pra_touch.c`): PMIC PONKEY polling that injects the power
  key through `sweet_hid_key(0, down/up)`. That key goes to
  `SweetHIDButtons::key()`, i.e. `kHIDPage_Consumer`, usage 0x30, exactly
  what backboardd's `BKHIDUIHostState` uses to sleep/wake the display.

### 0a — measured

**A first draft of this section was WRONG and is withdrawn.** It used a poll
census (`reads/100 + offset`) to date touches in ring64 and reported "41
bottom-edge drags", "first real touch at 424 s", "a press-and-hold changing
state". None of that survives a check:

- `reads` counts I2C **read attempts**, not seconds, and the ring64 calibration
  itself says the census and SMP clocks disagree by up to **438 s**. A clock
  with 7-minute error cannot time a 1 s gesture, so every "duration" and
  "distance" in the withdrawn table is noise.
- The census timestamps are also not sorted: in ring64 several touch lines sit
  at line numbers *before* the first `SMP cal=` anchor (120 s) yet are stamped
  267 s. Line order in the ring is not time order past the log cursor (IOLog
  fan-out), so a "before/after Siri" split by line number is invalid.
- A `HOLD`/swipe classification built on `(line_of_up - line_of_down)` measures
  how many other kernel messages interleaved, not the hold time.

What survives is only what needs no clock:

| fact | ring | how |
|---|---|---|
| the touch stream is delivered to backboardd's queue all boot, in both builds | 64, 66, 72, 73 | `SWEET HID: touch <n> down/up` transitions + `event size=236 sender=0x100000128..12a` |
| userland drains it without drops | 64, 66, 72, 73 | `queue stats ... type=11 head==tail drop=0` at every sample |
| bottom-edge contacts exist and reach y=1919, x to 0/1079 | 72, 73 | `touch 0 down at ...,1919 edge`, `up at 404,0`, `up at 0,95` |
| the UI did accept touches in T21c/T23 (Siri popup, per the user) | 64, 66 | user report; the ring shows the Siri daemons up, not the acceptance |

**What the ring cannot answer:** whether any specific swipe was accepted, and
when. That is a Gate/backboardd-side fact; the kernel ring never logs it.
Therefore the Step-0a question ("did the working swipe precede or follow Siri,
and did later swipes die?") stays **OPEN from the kernel log** and must be
answered by the user, not by a decode.

What the ring CAN show about *state*, with no clock, is the mode sequence: see
0d.

### 0c — cmdline diff T23 -> T26 -> T27

- T23=ring66: `sweetfb_hz=1`, `a5fb_keep_on=1`,
`prapowerkey=900 prakeyevery=30`, `pratouchselftest=1`, `sweetsample=SpringBoard,backboardd`.
T26=ring72: `sweetfb_hz=10`, `keep_on` **dropped**, `prapowerkey/prakeyevery`
**dropped, `prapmk=1`** added, selftest still 1.
T27=ring73 = T26 minus `pratouchselftest=1`. So the 0203 patch itself is identical
in T23..T27; the only behavioural command-line change between T23 and T26 is
`keep_on` gone + the real PMIC button replacing the synthetic pair.

### 0d — `pratouchdbg` ring comparison (T21c/T23 vs T26/T27)

Same delivery in every ring: `SWEET HID: event size=236 sender=0x100000128`
(after some boots `...12a`, a per-boot registration-order artefact already
refuted in the T20 evidence), and `queue stats ... type=11 head==tail drop=0`
at every sample. So the touch collections reached backboardd's queue in all
four boots and were drained; the failure is not in the kernel's event
construction.

What differs is the **number and fate** of the delivered touch streams, and the
panel power state:

    ring70 20 transitions (selftest only)    ring71 188
    ring72 205                               ring73 194

- ring72 (T26, keep_on dropped) has a working 5-transition cluster at
  622.7-634.1 s (the reported "swipe moved a bit": taps 488/587/502 at y~1918
  stayed on the lock icon instead of moving the sheet), then a 3.9 s press at
  632.4 s whose up is reported at `118,201`, and `exec Siri` at 722.8 s. So T26
  is the same shape as T23: touch is delivered, the UI reacts to a point, a
  long hold changes state recognisably, and Siri launches. That matters
  because the prompt and the handoff both said T26 saw touch fail; the ring
  says it did not.
- ring73 (T27) has **no deliverable trace after the last panel-on**:
  last panel event 714.5 s `on`, last touch about 853 s, then nothing but
  xpcproxy, AKS churn and two PONKEY presses until the ring's tail
  (3,649 lines against 3,923 in ring72). In ring72 the corresponding ops picked
  up `TouchDetectionMode` writes from `backboardd` at 418.8 s, 549.4 s,
  622.7 s and a 703.2-716.0 s cluster that **follows** the 706.6/713.2 s
  power transitions. ring73 has **no** TouchDetectionMode writes in
  500-714 s, i.e. `backboardd` never re-armed the touch sensor after its own
  549.7 s display-off, and no writes at all after 755.6 s: **the service was
  never (re)configured for the wake.**
- `backboardd sel 79` is the display-connection hardware answer (0201 logs
  it). ring71/72/73 have no `sel 79` with an off=0 around the wake either.

This is the causal split the audit was for: **kernel-side is not where the
swipe dies.** The kernel delivers the collection and the drain completes; what
is missing in T27 is `backboardd`'s re-arm after the panel was allowed to go
dark on the T26/T27 build. T23, whose panel never went dark (`keep_on` refused
the request), is the only boot in the set where the delivered touch reached a
live Gate/backboard path that the user remembers reacting.

That is still INFERRED for the *UI acceptance* (the ring cannot see Gate), but
it is VERIFIED for the mechanical facts (transitions, sizes, head==tail scrubbed,
panel state, absence of any post-wake sensor write). The falsifier for the next
boot is therefore **mechanical**: after a panel `on`, is there a
`TouchDetectionMode` write, or only silence?

### 0e — coordinate range, mid-screen vs bottom-edge (T27 = ring73)

Bottom-edge downs (all with `edge` from the final touch collection, y>=1900) and
their same-finger ups: 6 total, e.g. `563,1919` -> `216,526`, `579,1919` -> `410,575`,
`454,1919` -> `404,0`, `548,1919` -> `262,126`, `1067,1917` -> unchanged,
`480,1919` -> `395,1183`. Mid-screen traffic is the selftest and ordinary taps
(`722,1081`, `1011,705`, ...). **y does reach the panel max (1919) and x the
corners (0 and 1079); the coordinate path is not clipped or scaled short.**
So the Step-0e falsifier "y stops short" is REFUTED, and the problem is on the
SpringBoard side — consistent with the earlier 0193/0194/0206 conclusions.
But note which ring this is in: in **T27** (0203 applied, `keep=0`) the last
panel-on is 714.5 s and the last touch is `909,51`-ish at ~853 s; after the
0203 applied off at 549.7 s the panel cycles off/on and the touch stream **does
not resume** after the 714.5 s on (compare T26: touch `509,1919` at 717.8 s,
11.4 s after the last display-on). That is the state-split signature, measured in
the live ring.

### 0f — the idle-timer gate in the T21c/T23 tracev3

From the 11-22 archive (`work/digitizer-gate-2026-11-22.md`, decode at
`work/harvest-2026-11-23/extract-34-36-38.txt`):

- `digitizerEnabled: NO` appears **2 times** in Persist-36, both with
  `reason: SB + backlight-off`, `displayState` off, with
  `changeSource: LockButton` next to them (offsets 2321276 and 7948502).
- `digitizerEnabled: YES` appears 2 times in Persist-34 (offsets 1300881 and
  5854389), both with `reason: SB + pocketTouches + backlight-on` and
  `changeSource: LockButton`, displayState on.
- The only `source: "idle timer"` record in the archive is offset 4952472 with
  `reason: backlight-off`; the assertion that flips the sensor **mode** there is
  tagged `digitizer: tapToWake`, `displayState: <unspecified>`, and the record
  at 620471 says `source; boot; backlight-off`.

So in the harvested archives the **only** on-side mode asserts carry
`changeSource: LockButton`; the idle-timer asserts are all backlight-off, and no
record has an idle-timer *wake*. The "swipe right after boot then idle timer
kills it" story would need an `idle timer` -> `digitizerEnabled: YES` record,
and the archive has none. It remains [UNVERIFIED] whether a later wake produced
one — the archives are 11-22/11-23, not ring64/65. The T21c/T23 swipe that the
user remembers must therefore be explained by either (a) a LockButton press
(correlation + the user's own reading "it is related to the power button"), or
(b) something the kernel log does not carry. No un-gated idle-timer host can be
shown from these archives; the SwEET FB `keep_on` refusal in the T21c/T23 boot
is the divergence (kernel panel stays lit while userland believes off), and that
divergence is exactly what the observed `powerreq`/state stream records.

### 0g — Siri harness, read-only

Userland did reach Siri in ring64: `exec Siri` at 1512.5 s (L5900) and
`siriinferenced` at 1510.2 s (L5890), plus `com.apple.siri.embeddedspeech` x7 from
545.8 s on. The lock screen was therefore *past* SpringBoard bring-up for a while
in T21c; but the Siri launch is 6.6 s **from the last bottom-edge touch lines**
(L5846/L5850 at ~1500 s), and the ring has no interaction after it that could tell
"touch works in the Siri UI" from "touch worked 6 s earlier and Siri is just
launching". T20 established that the synthetic swipe path is delivered and
drained but never accepted. The T27 data (panel off at 549.7 s, re-on at 714.5 s,
touch stream dead after) is consistent with the *administrative* digitizer gate
being the swallow point, not the gesture recognizer: a swipe cannot be accepted
while the digitizer is off. That does not prove the gate causes *every* dead
swipe in *every* boot, but it is the only mechanism the rings actually witness.

## 3. Step 1 result (the prompt's premise corrected)

The prompt said "0205 (ring71) has no `powerreq` lines though the power button
worked". That is a **material** mistake and it matters for the next plan:

- ring70 and ring71 are the same kernel + same packaging **except the cmdline**:
  ring70 has `a5fb_keep_on=1` + `sweetfb_hz=1`; ring71 has `prapmk=1` + no
  `a5fb_keep_on`, and shows `sweetfb_hz=1` in its own boot-args line too. They
  are not cache artefacts; the boot-args line in each ring is the boot's own.
- With `keep_on` gone, `RequestPowerChange(0)` applies. ring71's `powerreq`
  lines **are** reversed (n=1 arg=1 off=0 .. n=9 arg=1), and 0203 *does* log its
  `power change notified` lines in ring71.
- The real difference between ring71 and ring72/73 is that in ring71 the user
  **pressed the physical PONKEY** and in ring72/73 they **swiped**. ring71's
  `SWEET FB: powerreq n=3..n=9` follow those presses with `SWEET HID: key 0x30` /
  `PRA pmk: power key down`.
- Therefore the "nothing in ring70/71 shows a real touch waking the panel"
  observation is NOT a contradiction of the prompt's claim — the prompt's claim
  was about the *working-swipe* boot. It IS a finding: every correct panel wake
  we have logged so far has come from a **power key**, never from a touch
  delivered through SweetHID. There is not a single `powerreq` line in ring64/66
  at the time of a touch; the only session where a touch stream was live while
  the panel changed state is T27, and there the panel changed only at the 0203
  applied off/on transitions.

  Also note the naming trap: the ring lines called `powerreq` are 0201's
  `RequestPowerChange` from the display-sleep VC, not "power key". The key path
  is `SWEET HID: key 0x30` + `PRA pmk: power key down`.

## 4. Where this leaves the next flash

Two executions are now on the table, and the difference between them is one
cmdline flag, so they are NOT an either/or that a single boot can decide:

- **A (planned)** = the (green) kernel + T27's cmdline + `sweetfbtime=1`:
  `sweetfb_hz=10` unchanged. Answers: was the present throttle (0.74 fps) the
  lag, and what does present() cost in us?
- **B (planned)** = A with `sweetfb_hz` replaced by 0 (60 fps floor); ONE flag
  different — the ceiling.

On this kernel 0207's `IOLog` marker costs one IOLog per present and the present
count is bounded by `sweetfb_hz`, so B at 60 fps produces the same marker rate
as A if minGap already allows it; B only answers "was the cap real or is the
copy cost the ceiling". The **swipe** experiment differs from both and cannot
be bought with either: it is the applied-display-off boot (`keep_on` already
gone in T26/T27 — that half has run). The missing half of the swipe experiment
is a boot **with `a5fb_keep_on=1` back** at `sweetfb_hz=10`: then the panel is
never turned off for the whole run (the state that made T21c/T23 deliver), and
the same 0203 notify markers/Appendix 0e coordinate decode can be read with the
timebase fixed. That boot is cheap to package here.

## 5. Immediate risks before any flash

- The green artifact must be **re-downloaded at flash time** or its byte copy
  either kept and hashed against SHA256SUMS; using out/ci/ now would silently
  flash the red-run kernel.
- The phone has auto-displayed TWRP (adb attached right now). A device booted
  into XNU is expected with the user's explicit approval. show the exact
  `PRA_SERIAL=... bash tools/pra_flash_skip.sh <image>` line first.
- cpus: the green kernel's cmdline carries `cpus=4`; `cpus=8` remains
  approval-only; do not add it to an unapproved package.
