## 0d — the decisive state difference (positive evidence, no clock)

**T25+ applies the display-off; T14..T23 refuses it.** Verified by literal
count in each ring (the log prefix really is `A5XELTE FB:`, not `SWEET FB:`):

| ring | `A5XELTE FB: display-off request ignored (keep_on)` | `powerreq ... keep=0 applied=1` (off) | `power change notified (off=1)` |
|---|---|---|---|
| 62 / 63 (T20 / T21a) | 2 / 2 | 0 (0201 not in) | 0 (0201 not in) |
| 64 (T21c) | 30 | 0 (0201 not in) | 0 |
| 65 (T22) / 66 (T23) | 5 / 5 | 0 | 0 |
| 70 (T24-era) / 71 (T25) | 0 / 0 | 2 / 4 | 2 / 4 |
| 72 (T26) | 0 | 2 | 2 |
| 73 (T27) | 0 | 2 | 2 |

In the T21c/T23 boots the panel never enters the off state: backboardd asks;
the kernel replies `kIOReturnSuccess` and **ignores** the request
(`A5XELTE FB: display-off request ignored (keep_on)`), and vsync keeps painting
(`swap 4..9` straddle the refusal). In T25..T27 the same request is honoured:
`display off` + `power change notified (off=1)` appear, and a later request
turns it back on. Every delivered touch stream in T25..T27 therefore runs under
a panel power state machine that really sleeps - which the T23 boot never had.

Second state difference: **`TouchDetectionMode` writes** (0202's property
channel; backboardd re-arming / re-moding the digitizer service):

| ring | writes | own order |
|---|---|---|
| 70 | 5 | first before any touch; last at 639 s (before the 4453-line touches) |
| 71 | 20 | before the first press, then again after each off->on |
| 72 | 12 | at 359/419 s, then **549 s (right after the off)**, **622-634 s**, **703-716 s (right after the last on)** |
| 73 | 10 | 377, 494, 544.6, 715.6, 735.4, 753.8, 755.6, 773.9 s, then 2 at the very tail |

So in **T26** backboardd wrote the sensor mode after the panel turned back on
(714.1-716.0 s) and then userland touched (717.8 s). In **T27** the wake writes
happen too (714-773 s), but the *last* bottom-edge touch batch (L3340-L3623,
which is the ring's final section) has **no** `TouchDetectionMode` write after
it - the last write in the ring is L3561-3563, which is *inside* the bottom-edge
batch, and after L3563 the touch stream is silent. Treat this as an ordering
fact only: ring line numbers are not time, and the ring can wrap/reorder; the
claim "no re-arm after the last touch" is INFERRED, not proven.

## What this does and does not establish

Established by the rings (VERIFIED, no clock):

1. The panel was allowed to sleep from T25 on; every boot since then has applied
   `powerreq off=1` + `display off` + the 0203 notify line, none of which exist
   in T21c/T23 (the keep_on refusal instead).
2. The T27 swipe attempts do reach the kernel with `edge` and full-range
   coordinates (`y=1919` downs, `up at 404,0`, `up at 0,95`).
3. The kernel builds and enqueues the 236-byte digitizer collection and
   backboardd drains the queue (`head==tail`, `drop=0`).
4. Therefore the dead swipe is **not** a kernel delivery bug; it is a
   userland-side acceptance bug that only appears in the boots where the panel
   is allowed to sleep.

NOT established, and the audit must not pretend otherwise:

- Which touch (if any) the UI accepted in T21c/T23. The Siri popup is a
  userland event; the ring has no gesture record, and the user's memory of the
  swipe working is not dated or quantified. [UNVERIFIED]
- That the display-off application *causes* the acceptance failure. It is
  correlated in every boot (T25/T26/T27 all apply it and all fail; T21c/T23
  all refuse it and the swipe reportedly worked once), but the `a5fb_keep_on`
  flag changed in the same cmdline step as `pratouchselftest` removal and
  `prapmk`, so it is confounded with the boot generation. [INFERRED, not
  causal]
- That a touch wakes the panel in any boot. No ring shows a touch before the
  `powerreq` that follows a `key 0x30` / `PRA pmk` down. If anything the
  opposite is shown: in T25 the wakes follow the presses. [REFUTED as stated]
