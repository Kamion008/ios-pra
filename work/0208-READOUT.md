# 0208 READOUT — mask-only discriminator (pre-registered 2026-12-08, BEFORE the build/flash)

Interpretation is fixed here, before any T30 data exists. Patch:
`xnu/patches/0208-pra-hid-mask-disable.patch` = 0202 minus the four
Will/DidUpdateMask writes (child + collection), everything else 0202 added
KEPT (host-state keys published, the setElementValue accept net, the
keyvalue log, SurfaceDimensions). Image: 0207 stack + 0208, the 532 B T23
cmdline verbatim (incl. `prapowerkey=900 prakeyevery=30`, NO `prapmk=1`),
`PRA_DRAM_MB=1024` (the 1408 default panics — T28). Recorded as T30 in
`work/boots.md` with the image sha.

## 0. What this boot isolates

T30 vs T29 (C1-1gb): identical kernel stack + 0208, identical cmdline,
identical 1024 MiB window. The ONLY delta is the removal of the four
`setIntegerValue(Will/DidUpdateMask, …)` writes. T29 decoded to 1,757
`ignoring subevent with nonzero didUpdateMask` drops + 611 `ignoring touch
event ((backlight dim/off))` drops with the swipe dead; T22/T21c — the boots
where the swipe worked — ran with NO masks set. If the 0202 mask was the
cause, removing it restores the swipe.

## 1. Near-automatic readouts — these prove ONLY that 0208 applied, NOT causation

| readout | expected on T30 | proves |
|---|---|---|
| ring/tracev3 marker `SWEET HID: digitizer update masks set=0 (0208 DISABLED, cumask=…)` | prints once, on the FIRST touch() call (it is touch-gated like the display-integrated marker — no touch, no line) | 0208 compiled in and ran |
| `ignoring subevent … didUpdateMask` drops in the new tracev3 boot | ~0 (the guard reads that mask; removing the mask removes the drops BY CONSTRUCTION) | nothing about causation |
| CI: `0208 DISABLED` strings assert + zero-skip guard | green | the patch applied |

A boot showing these with the swipe STILL dead is the expected shape of the
negative branch below — the drops going to zero is not news either way.

## 2. The ONLY informative signal — swipe behavior (user report)

| T30 outcome | reading |
|---|---|
| bottom-edge swipe unlocks / home screen reachable | **the 0202 mask was the cause** of the dead swipe (INFERENCE until re-tested keyless: then the deliverable = a keyless boot with the mask removed, and taps re-tested there) |
| swipe STILL dead | **the mask was NOT the (only) cause** of the dead swipe |

## 3. What a dead swipe after 0208 does NOT rule out (must stay visible)

- 0202 BUNDLES the mask WITH the host-state advertisement + accept-net +
  SurfaceDimensions, and 0208 keeps all of those. A dead swipe after 0208
  does NOT exonerate the mask+advertisement COMBINATION. That is what 0209
  (the full 0202 revert, held in `work/0209-hold/`) discriminates.
- It does not exclude the separate backlight rejection path: the 611
  `ignoring touch event ((backlight dim/off))` drops in T29 are a different
  guard and 0208 does not touch that path.
- It does not speak to the OPEN question from T29: is the guard the ONLY
  delivery path? (T26/T27 had taps react WITH the guard active.)

## 4. Also record on T30 (whatever the swipe verdict)

- **taps**: did taps react? (T29 = UNKNOWN, never reported.)
- **backlight-drop count** in the new boot's decode: 0208 should NOT change
  it (~611-class, user-activity dependent). A collapse to 0 would be
  unexpected and must be investigated, not celebrated.
- the marker's `cumask=` value (the union that WOULD have been set — sanity:
  nonzero, i.e. the arithmetic survived; a 0 would mean the transform broke
  something).
- wall-clock: the harvest's timesync record is needed for the drop timestamps
  (T29's died with the deleted raw userdata).

## 5. Decision tree after T30 (HANDOFF §6)

- 0208 swipe WORKS → mask was the cause → next: keyless re-test (the
  deliverable boot), taps re-tested there.
- 0208 dead + 0209 WORKS → something in 0202 OTHER than the mask
  (advertisement / accept-net / SurfaceDimensions) is the cause → bisect
  within 0202. (0209 = full revert, held; swap-in procedure in its header.)
- 0208 dead + 0209 dead → 0202 is NOT the cause; the regression is elsewhere
  (0203/0205/0207, the cmdline, or deeper).

## 6. Confounds kept visible (not fixed — one variable at a time)

- No `prapmk=1` on this cmdline: the real power button will be unresponsive
  (the T29 INFERENCE — missing arg, not a 0205 regression). Do not "fix" it
  inside 0208.
- `a5fb_keep_on=1` + `sweetfb_hz=1` + the synthetic `prapowerkey=900` pair:
  all IDENTICAL to T29, so they are controlled, not confounds, for this
  comparison.
- The 0207 present-rate fix (1.92 MHz timebase) is in both T29 and T30 —
  controlled.
