# UUID→T# mapping, drop buckets, and the didUpdateMask guard verdict — 2026-12-07

Session-0 deliverable for `HANDOFF_2026-11-30.md` §5 items 1–3. Host-side,
read-only on the phone (device found in TWRP, `adb recovery`, untouched).
Everything below is recomputed from the 2026-11-30 userdata harvest
(sha256 `08f6b6c028c46715f6a841bf5243db7d39980be9106c8029e16b048c1d30165a`,
re-verified this session) — the handoff's §4 drop table is reproduced exactly,
and its open questions are answered. **Addendum (same day, later): §8 adds the
T29 (C1-1gb) decode and the extra 0x41 boot; §1/§2 are updated accordingly.**

Labels: VERIFIED = file:line/command in this note; INFERRED = reasoning from
VERIFIED facts; UNKNOWN = not established.

---

## 0. Method (and the verification anchors)

1. **timesync parse** (`work/parse-timesync.py`): the harvest's
   `meta/timesync/0000000000000002.timesync` (4,960 B) holds **44 boot
   records** (sig `0xbbb0`, header 48 B: uuid @+8 raw 16 B, timebase 3125/6
   @+24, BootTime i64 @+32 = ns since epoch, then 32 B `0x207354` sync
   records). Every boot's wall clock is epoch + ~30.37–30.41 s (the port never
   sets an RTC), so BootTime cannot date a boot — but **record order is
   chronological** and the last record is the last boot.
2. **archive→UUID scan** (`work/map-tracev3-uuids.py`): every tracev3 header
   chunk carries the boot UUID at file offset **0x90**. All 64 files matched
   exactly one of the 44 timesync UUIDs (VERIFIED: the scan output; no file
   unmatched, no file with two UUIDs).
3. **Pre-T22 harvest size match**: `work/harvest-2026-11-23/` (pulled 11-23
   14:21–14:23 UTC, i.e. **before** T22 flashed at 14:42:18 UTC per
   `work/boots.md`) contains Persist-34..38 with sizes 10394128 / 10414168 /
   10472736 / 10449456 / 6927480 B — byte-identical sizes to the 11-30
   harvest's 0x34–0x38. So 0x34–0x38 were fully written by the last boot
   before that harvest = **T21c**. VERIFIED.
4. **Ring cmp**: `cmp -n 4194816 work/ring66.raw work/ring67.raw` and
   `… ring68.raw` both return **rc=0** — the 4,194,816-byte ring CONTENT is
   byte-identical across ring66 (T23), ring67 (pulled 11-23 19:45 UTC, the
   T24 panic window) and ring68 (pulled 11-28 15:40 UTC). `cmp -l` confirms
   every differing byte position (4194886, 4194896, 4194897, 4194902, …) is
   ≥ 4194886 — inside the 98-byte dd status text at the tail. So T24 wrote
   zero ring bytes (panic before any flush), and no boot LEFT EVIDENCE
   between 11-23 19:45 UTC and 11-28 15:40 UTC — a silent panic boot would
   be invisible to both ring and timesync, so "left evidence" is the
   defensible claim, and it is all the mapping needs. VERIFIED (2026-12-07 re-run:
   `cmp -n` rc=0 is the whole-content proof, not just the first difference).
5. **Decode**: `uparse` rebuilt per `work/logparse/README.md` (module cache
   copy + `timebase-3125-6.patch` — note the patch needs `-p1`, the README's
   `-p0` is wrong, fixed) against a logarchive dir of symlinks
   (Persist/ + timesync/ + dsc/ + uuidtext/ + root XX symlinks; uuidtext/dsc
   re-extracted this session with `work/extract-tree.py`, 445 files /
   148,560,010 B). Anchors: T27 (0x40) = **232,360 records, 0 unresolved,
   367 drops, uptime span 0.008–884.001 s, buckets 720:69 830:79 840:50
   850:28 860:91 870:48 880:2** — the windows match
   `HANDOFF_2026-11-30.md` §1/§2 and the bucket list matches its §5 item 2
   (and the session prompt's State section) exactly. Span caveat: §1's table
   says 0–883.9 s because the analysis extract's last record is the last
   NEEDLE-MATCHING record; the full-decode span is 0.008–884.001 s; the
   handoff's "884.4 s" is unreconciled (0.4 s, prior-session computation —
   the drop windows, which carry the conclusions, match to 0.01 s).
6. **Uptime convention**: record `Time` is wall clock = epoch + BootTime +
   uptime; uptime = Time − BootTime (per-boot offsets in §7). **T29 is the
   exception**: its timesync record died with the deleted 14.7 GB raw userdata,
   so the decoder prints raw mach ticks; scale by 3125/6 (§8.1).

## 1. The mapping table (Session-0 task 1)

Boot order fixed by the timesync record order (#38 = oldest of the seven,
#44 = newest = T27) and cross-checked four ways (sizes, ring pulls, kernel
fingerprints in the traces, drop counts).

| # | boot UUID | archives | T# | image / kernel | cmdline fingerprint | drops (recomputed) | trace span / touches | user report / outcome |
|---|---|---|---|---|---|---|---|---|
| 38 | `9cff1565e3a141c19ac4e0523b934f2e` | 0x34–0x38 (5 files, 48.6 MB) | **T21c** | `dd8bb8c5…`, 0200 kernel (CI 45060007169) | 532 B: `a5fb_keep_on=1 sweetfb_hz=1 pratouchselftest=1 prapowerkey=900 prakeyevery=30` | **0** | 0–4209.2 s / 558 transitions | **touch worked, phone UNLOCKED into iOS** (user 11-22 19:5x–20:1x UTC); intermittent, correlated with the synthetic power pairs |
| 39 | `141ad405c9f74051b96acf9ffee5aa7f` | 0x39 (9.2 MB) | **T22** | `bd2ad84a…`, 0201 kernel `5b3aae40…` | T21c byte-for-byte | **0** | 0–1206.6 s / 27 transitions | no user touch report recorded; ring65 = the 0201 fork ladder |
| 40 | `3f053761342145d5872614bc2cb0888a` | 0x3a (9.6 MB) | **T23** | `383dd8d9…`, 0202 kernel `f4a5fb83…` | T21c byte-for-byte | **2863** | 0–1089.5 s / 183 transitions | "touch worked exactly as last time — only after a power-button press" (user 11-23) |
| 41 | `754f541f5d2d46398ac6dc7859812658` | 0x3b–0x3d (3 files, 24.8 MB) | **ring70 boot — UNDOCUMENTED** (image not recorded) | 0203 kernel fingerprint (`power change notified` ×3; 0204 indistinguishable) | trace+ring boot-args (trace's own, at uptime 10.151 s in ring70.jsonl; ring70-full.txt:173): `sweetfb_hz=1 … pratouch=1 pratouchreset=1 pratouchdbg=1 pratouchselftest=1`, **no keep_on, no prapmk, no prapowerkey/prakeyevery** | **0** | 0–1746.0 s / 9 transitions | none recorded; all 9 touches were backlight-ignored (§3) |
| 42 | `6c3e03a9da104c24b37d3836d406dba9` | 0x3e (6.2 MB) | **T25** | `out/pra-xnu-0205-1gb-keyless-pmk.img`, 0205 (CI 46171817761) | `sweetfb_hz=1 pratouchselftest=1 prapmk=1` | **2826** | 0–878.1 s / 189 transitions | "ok so it worked" — the REAL power button (user confirmed on phone) |
| 43 | `612ed904a4174e018319aa54bdc0497e` | 0x3f (3.6 MB) | **T26** | `out/pra-xnu-0205-1gb-pmk-fb10.img` `b8d3caa2…`, 0205 + hz=10 | `sweetfb_hz=10 pratouchselftest=1 prapmk=1` | **2126** | 0–922.8 s / 186 transitions | "swipes not taking, laggy" (user); ring72 shows a 5-transition cluster that "moved a bit" |
| 44 | `dbb0516275274adb8bbfaba16130b693` | 0x40 (4.4 MB) | **T27** | `out/pra-xnu-0206-1gb-fb10.img` `d8097bf1…`, 0206 (0206 patch SKIPPED in CI — T27 ≡ T26 code) | `sweetfb_hz=10 prapmk=1`, **no selftest** | **367** | 0–883.9 s / 193 transitions | lock screen reached, UI flush, bottom-edge swipes dead, **some taps reacted** (user 11-29) |
| 44b | `938ee6c0b7894d86a6522187fec07e26` | 0x41 (93 KB) | **extra T27-image boot — provenance UNKNOWN** | 0206/T27 image (INFERRED: cmdline byte-identical to ring73/T27) | 477 B, byte-identical to T27: `sweetfb_hz=10 … prapmk=1`, **no selftest** | **0** | 0.007–212.296 s / zero touch reports | stalled before touch: `exec SpringBoard` 70.45 s, `exec backboardd` 84.95 s, xpcproxy `exit(78)` loop (48 init failures); date/trigger UNKNOWN; **NOT C1** (C1's 532 B cmdline is only in 0x42–0x43; §8.5) |
| 45 | `608a4413eaf54d6a84188c3a7e0e2d6e` | 0x42–0x43 (2 files, 10.7 MB) | **T29** | `out/pra-xnu-0207-t23cmd-green-1gb.img` `de98398a…`, 0207 green + 1024 MiB ADT window (`0x40000000`) | 532 B: T23 cmdline (trace record 544 chars incl. prefix; `a5fb_keep_on=1 sweetfb_hz=1 … pratouchselftest=1 prapowerkey=900 prakeyevery=30`; 11 critical args) | **1757** | 0.007–1193.174 s (scaled ×3125/6) / 99 ring touch downs | home screen NOT reached; swipes dead "as previous boots, nothing changed"; real power button unresponsive; tap reaction UNKNOWN. Guard fired; digitizerEnabled=YES throughout the drop windows (§8) |
| 46 | `da44092a9590495cb77c551cf96a1a2f` | 0x44 (1 file, 7.9 MB) | **T30** | `out/pra-xnu-0208-t23cmd-1gb.img` `442535cb…`, 0208 mask-only + 1024 MiB ADT window (`0x40000000`) | 532 B: T23 cmdline verbatim (incl. `prapowerkey=900 prakeyevery=30`; 11 critical args) | **0** guard + **151** backlight | 0.15–1176.05 s (wall-clock, timesync boot#47) / 140 trace touch transitions (145 ring) | home screen REACHED (user, first time) BUT touch wake-gated: "worked after the power key, stopped when pressed again". Guard drops 0 (0208 applied); all 151 backlight ignores in display-OFF stretches; digitizerEnabled tracks displayState 1:1 (§9) |
| 47 | `e6f0e6fc80974171919f2e6a01be09a7` | 0x45–0x46 (2 files, 11.7 MB) | **T31** | `out/pra-xnu-0208-1gb-keyless.img` `60209b02…`, 0208 KEYLESS + 1024 MiB window | 501 B: T23 minus `prapowerkey=900 prakeyevery=30` (11 critical args) | **0** guard + **215** backlight | 0.15–1236.24 s (wall-clock, timesync boot#48) / 14 trace transitions (20 ring) | touch DEAD (user): keyless = ZERO wake sources (LockButton 0, NotificationDeviceWake 0); gate latched @344.40, re-latch @611.10, never woken; all touches in OFF stretches (§10) |
| 48 | `340a8013cdd644ac842ee17c88e0fddd` | 0x47 (1 file, 2.6 MB) | **T32** | `out/pra-xnu-0208-1gb-realkey.img` `1880ecc4…`, 0208 + REAL power key (`prapmk=1`) + 1024 MiB window | 510 B: T31 + `prapmk=1` (11 critical args) | **0** guard + **21** backlight | 0.15–795.05 s (wall-clock, timesync boot#49) / 32 trace transitions (54 ring) | **THE REAL KEY WORKS** (user a/b yes): press 1 → `unlockUIFromSource:Siri` wake + `Now preventing system idle sleep` → no idle re-latch to trace end → 26 delivered ON-window transitions (continuous); press 2 = the 0205 watchdog-up quirk (no toggle) (§11) |

Kernel fingerprints per archive (VERIFIED, grep counts in the decoded traces):
`powerkey arm` present in all (0200+); `marked display-integrated` from T22
(0201); `update masks set` + `hoststate keys published` from T23 (0202);
`power change notified` from the ring70 boot (0203); `PRA pmk` from T25
(0205 + prapmk). The sequence 0200→0201→0202→0203→0205 matches the flash
order exactly.

**T24 (the 1.375 GiB panic) has no timesync record and no archive** — it
panicked ~2 s into kernel init, before logd; ring67 is byte-identical to
ring66 (§0.4). The "extra" 7th record versus the 6 documented boots is the
**ring70 boot**: an undocumented iOS boot on 11-28 between 15:40 and 17:14
UTC (ring68 = no new content at 15:40; ring70 = new content at 17:14),
running the 0203 kernel with a keyless/no-keep_on cmdline. Its image is
UNKNOWN (not recorded in boots.md; the 0203-1GiB package from the 11-23
night is the obvious candidate but that is INFERRED, not verified).

## 2. Drop buckets per 10 s (Session-0 task 2)

Recomputed from the decodes (`work/bucket-drops.py`); T27 matches the prompt
exactly. Windows = gaps > 30 s.

- **T21c / T22 / ring70: 0 drops** (no buckets).
- **T23** (2863): 630:69 | 870:91 880:181 890:169 900:542 910:383 920:372 |
  990:140 1000:432 1010:99 1020:178 1030:109 1040:78 1050:20.
  Windows: 634.99–637.08 (69), 876.48–929.98 (1738), 991.43–1050.52 (1056).
- **T25** (2826): 360:2 | 580:15 590:102 600:165 610:152 620:155 630:165
  650:125 660:74 670:60 680:312 690:512 | 760:79 770:93 780:79 790:24
  800:28 810:42 820:274 830:117 840:247 860:4.
  Windows: 361.66–361.76 (2), 587.73–693.63 (1837), 761.89–865.12 (987).
- **T26** (2126): 610:14 620:151 630:102 | 660:67 680:298 690:93 700:109
  710:31 720:139 730:62 740:36 | 780:87 790:4 800:63 810:34 820:134 830:25
  840:96 850:100 860:279 870:53 880:39 890:2 900:60 910:48.
  Windows: 610.97–631.40 (267), 666.90–745.35 (835), 785.35–912.97 (1024).
- **T27** (367): 720:69 | 830:79 840:50 850:28 860:91 870:48 880:2.
  Windows: 725.32–729.42 (69), 830.61–881.02 (298).
- **T29** (1757): 900:115 910:144 920:94 930:93 940:111 950:59 |
  1020:68 1030:63 1040:61 1050:361 1060:159 1070:288 |
  1140:6 1150:24 1160:28 1170:19 1180:64.
  Windows: 906.47–959.74 (616), 1026.81–1079.24 (1000),
  1144.35–1188.11 (141). Ignores (611): 703.68–707.86 (61),
  960.85–1016.92 (255), 1081.41–1091.59 (236), 1127.93–1133.69 (59).
  Times scaled ×3125/6; the display/digitizer timeline and the ring join
  are §8.

Window/gap verification (re-run 2026-12-07): largest inter-drop gaps — T23
239.4 / 61.4 / 4.3 s, T25 226.0 / 68.3 / 19.9, T26 40.0 / 35.5 / 15.4, T27
101.2 / 9.2 / 7.0. Only gaps > 30 s split a window, so the empty 10 s
buckets inside a window are consistent with the window lists: T25's empty
640–649 bucket sits inside window 587.73–693.63 (gaps around it < 20 s),
while T26's 630→660 boundary (35.5 s) IS the window split the list shows.

Counterexample hunt (2026-12-07): every 10 s bucket in the 0202+ boots with
touches > 0 and drops == 0 was examined. No true counterexample exists:
bucket-0 hits are the "touch registered" boot line (counter artifact); the
selftest buckets (T23 220, ring70 230, T25 200, T26 270) fire at the queue-
open instant — the events are enqueued before "queue notify armed" (T23:
222.4 vs 239.1 s; T25: selftest 201.33 vs armed 209.0, reviewer-verified;
T27: open 208.7 / armed 214.3 s) and no rejection of any kind is logged
for them; the backlight-closed buckets are path-1 ignores
exactly as the model predicts; T27's 120–200 s touches (122 transitions,
multi-finger) predate the queue open — enq=0 at the 380.66 s stats line
proves nothing was enqueued before then. The selftest cases are the one
place the logs cannot distinguish "never reached the guard" from "reached
and not dropped" — recorded as a limitation, not a counterexample.

**Do the drops sit inside gesture windows or across all touch? — Across all
touch that reaches them.** The decisive fact (VERIFIED in every boot):
backboardd has **two mutually exclusive touch-rejection paths**, and in
every bucket examined drops occur on only one of them (bucket-level
evidence — the only mixed buckets are wake/sleep transitions):

1. `ignoring touch event ((backlight dim/off))` — the whole collection is
   dropped when userland's backlight state is dim/off. Counts per boot:
   T21c 2012, T22 9, T23 1183, ring70 145, T25 1036, T26 44, T27 83.
2. `ignoring subevent with nonzero didUpdateMask` — the guard, per subevent.

Per 10 s bucket (`work/overlay.py`, saved as `overlay-<boot>.txt`), every
bucket with touches and gate-open shows DROPMASK > 0 and (almost) no ignores;
every bucket with many ignores shows no drops. The only mixed buckets are
wake/sleep transition buckets. Concretely:

- T23: the 635 s window (69 drops) is a bottom-edge swipe
  (`631,1919 edge` → `499,940`, kernel line at 634.977, first drop at
  634.986 — 9 ms); the 652–840 s touches (621,1881 / 580,1883 / 1050,1762 /
  573,1846 …) were **backlight-ignored**: the 627.65 idle-sleep fade drove
  the backlight factor to 0 at 646.877 (20 s watchdog 651.749, state Off
  completed 653.208 — a 25.56 s fade; reviewer-verified from t23.jsonl),
  and the ignores start at 652.20. The 635 s drops sit 7.3 s INTO the fade
  while the factor was still > 0 — the gate follows the backlight factor,
  not the BLS state label (best fit; the exact predicate is not in the
  logs). Hence no drops for 652–840.
- T25: the 361.66 s anomaly is a **plain tap at 113,78** (not an edge, no
  Siri, before the first systemGestures rule at 562.9) — 2 drops (down+up
  collections). The guard is gesture-agnostic.
- T27: the 120–200 s touches predate the queue open (208.7 s) — never
  enqueued; the 380 s 4-finger touch was backlight-ignored (83 ignores at
  380.7–382.3); drops only at 725.3+ (gate open after the 707.7 ActiveOn).
- T21c: 558 transitions, 2012 backlight-ignores, **0 drops** — including
  gate-open stretches whose touch counts were verified 2026-12-07:
  650–660 s: 10 touches, 890–900: 25, 1230–1280: 24, 1350–1390: 13,
  1470–1500: 18 — 90 real touches, 0 ignores, 0 drops. T22 likewise:
  12 transitions at 1154.4–1162.8 s passed the gate (ActiveOn at 1111.34)
  with **zero drops** — and they are bottom-edge swipe attempts
  (610,1913 edge → 385,375; 614,1908 edge → 492,571; 582,1886 edge →
  395,572; 596,1892 edge → 538,168; + one two-finger pair), i.e. the same
  gesture class that dies on 0202+ kernels passed clean on 0201. Whether
  the T22 UI accepted them: no user report recorded — UNKNOWN.

Drop cadence inside a window: ≥1 drop per enqueued collection at ~14 ms
(= the 10 ms input poll + processing). Single-finger collections map ≈1:1
onto the enq deltas — T27 window 1: enq 83→150 (+67) vs 69 drops; window 2:
enq 152→436 (+284) vs 298 drops — the +2/+14 excess is multi-finger
collections (>1 child each), so "one drop per touch() call" is FALSE as
stated; the correct statement is "one drop per child, ≥1 per call". The
millisecond joins ARE verified (re-run 2026-12-07): first kernel touch →
first drop = +9 ms (T23 634.977 `631,1919 edge` → 634.986), +2 ms (T25
361.656 `113,78` → 361.658), +11 ms (T27 725.306 `563,1919 edge` →
725.317). The per-call accounting itself is INFERRED (the trace does not
log per-collection masks).

## 3. Is the guard system-gesture-observer-only? (Session-0 task 3) — NO

First-event times per boot (VERIFIED, decoded traces):

| boot | first systemGestures-Main rule | first SiriHostedScene | first drop |
|---|---|---|---|
| T21c | 547.7 | 1498.2 | — |
| T22 | 583.4 | 884.5 | — |
| T23 | 587.0 | 882.1 | 635.0 (**pre-Siri**) |
| ring70 | 577.0 | — | — |
| T25 | 562.9 | 659.1 | 361.7 (**pre-SG, pre-Siri**) |
| T26 | 564.3 | 683.1 | 611.0 (**pre-Siri**) |
| T27 | 518.8 | 748.6 | 725.3 (**pre-Siri**) |
| T29 | 601.3 | 922.5 | 906.5 (**pre-Siri**) |

Sample caveat: the ordering claim covers the 5 drop-positive boots. The 3
drop-free boots cannot confirm or refute it (T21c did have a Siri scene at
1498.2 with 0 drops — explained by the missing masks, not by the missing
scene).

- In **every** drop-positive boot the first drop precedes the first Siri
  scene → Siri is not required.
- T25's first drop (361.7) precedes even the first logged systemGestures
  rule (562.9) → the guard does not wait for the observer's first rule push.
- T25's 361.66 drop is a plain mid-screen tap; T23/T27's windows contain
  taps and swipes alike. The guard fires on subevents that reach it
  regardless of position (the 113,78 mid-screen tap dropped) or edge flag
  — not edge/Siri-specific; per-gesture-class treatment is not separately
  measured, and "every subevent that reaches it is dropped" is bucket-level
  evidence (§2's selftest limitation stands).
- T29 sharpens this: first systemGestures-Main rule 601.3 s, first
  SiriHostedScene 922.5 s (95 records, 2 of which also name
  systemGestures-Main; last 1151.1 s), first drop 906.5 s —
  16 s **before** the Siri scene existed, and the D1/D3 windows contain
  mid-screen taps/drags (§8.4), so the guard is still not Siri- or
  edge-gated.
- The HANDOFF's "Siri/system-gesture windows" reading of T27 was a temporal
  artifact: the user only swiped while the screen was on, and the screen was
  on during the Siri sessions. The real gate is the **backlight state**
  (path 1 above), not the scene.

**The causal chain (steps 1/3/4 VERIFIED, step 2 bucket-level INFERRED,
delivery-path mechanism UNKNOWN):**

1. 0202 (`xnu/patches/0202-pra-hid-hoststate-contract.patch`) sets a fixed
   nonzero `umask` (X|Y|Touch|Range|EventMask|Identity|Index|IsDisplayIntegrated)
   on **every finger child** and a nonzero `cumask` on the collection —
   `SweetHIDTouch::touch()`, "once, before first touch" marker at first use.
2. backboardd's guard (disasm @0x10006d288 per HANDOFF §3: reads the
   subevent's `kIOHIDEventFieldDigitizerDidUpdateMask`, nonzero → log 0xCD925
   + skip) then skips **every** subevent of **every** collection that gets
   past the backlight gate — on 0202+ kernels. Caveat (review pass 2):
   0202 bundles the host-state advertisement WITH the masks, so "the masks
   made the guard fire" is not fully separated from "0202 changed which
   path backboardd takes"; the disasm (the guard reads the subevent's
   mask) strongly favors the masks, and 0208 is what actually
   discriminates.
3. Pre-0202 kernels (T21c 0200, T22 0201) set no masks → the guard never
   fires even with the gate open (T22's 1150–1169 s touches; T21c's five
   gate-open stretches) → **0 drops** — and T21c is the boot where the
   user (user report, not a log fact) unlocked the phone with touch.
4. ring70 (0203, masks set) has 0 drops only because it had **zero gate-open
   touches** (all 9 transitions + 145 collection-events were
   backlight-ignored) — it is not a counterexample.

What the logs cannot show (UNKNOWN, needs disassembly or a kernel experiment):
whether the guard's path is the **only** delivery path or a secondary
(observer/system-gesture) path. The user reports favor "secondary": T26/T27
say *some taps reacted* while bottom-edge swipes (system gestures) stayed
dead — taps surviving while swipes die is exactly the signature of a guard
that guts the system-gesture delivery but not the focused-scene delivery.
INFERRED, not proven.

## 4. Corrections to HANDOFF_2026-11-30.md

- §4 "The only drop-free archive is the pre-0202 T21c lock-screen test" —
  **wrong**: T22 (0x39) and the ring70 boot (0x3b–0x3d) are also drop-free,
  for two different reasons (T22: pre-0202 masks + little touch; ring70:
  masks set but zero gate-open exposure).
- §4 "if the T23 archive maps to a drop-positive UUID, the guard is likely
  benign for ordinary touches and is NOT the swipe blocker" — the mapping is
  done: T23 = `3f053761…` = drop-positive (2863). The guard is **not benign
  for the delivery path it sits on** — it drops 100% of the subevents that
  reach it (bucket-level, every boot). Whether that path carries the swipe
  (and only the swipe) is the one open mechanical question (§3, UNKNOWN).
- §2's "Siri-system-gesture windows" — refined: the gate is the backlight
  state; Siri/systemGestures correlation is temporal, not causal (§3).
- §5 items 1–3 — done here (§1, §2, §3).

## 5. What this means for the one flash decision

C1 (`out/pra-xnu-0207-t23cmd-green.img`) is still the right next boot —
cheap, it boots, and **C1's kernel (green 0207 stack) contains 0202's
masks**, VERIFIED from the image itself (2026-12-07): the gzip stream at
image offset 0x800 decompresses to 17,141,760 B whose `SWEETXNU` payload
sits at 0x80000 with its cmdline at 0x80048 = the 532 B T23 cmdline
(`a5fb_keep_on=1 sweetfb_hz=1 ... sweetsample=SpringBoard,backboardd ...
pratouchselftest=1 prapowerkey=900 prakeyevery=30` + the 11 critical
args); the 0202 marker strings are inside the payload (`SWEET HID:
digitizer update masks set` @0x1c1d89, `hoststate keys published`
@0x1c1cab, `MultitouchHostStateKeys` @0x1c1c69) together with the 0207
markers (`SWEET FB: present avg` @0x1c113d, `SWEET FB: panel` @0x1c105a).
The green kernel on disk (`out/ci-green/kernel.development.pra`,
`dc0c3463...`) carries both 0202 markers under the CI-guard method, no
patch 0203–0207 mentions `UpdateMask` (grep empty), and
`.github/workflows/xnu.yml:380,385` asserts the 0202 markers at CI time.
The A/B/pmkrep images were then checked the same way: all three carry the
same 0202+0207 markers in the same 17,141,760 B payload — "A/B carry the
same masks" is VERIFIED, not assumed.

**But C1 is NOT a clean single-variable discriminator** (review pass 2,
accepted). Versus T27 it changes four things at once: keep_on (absent→1),
the kernel stack (0205/0206→0207), the present rate, and the synthetic
key + selftest. The present-rate change is the big one: 0207 fixed the
donor's 26 MHz timebase to PRA's 1.92 MHz (the patch comment states it:
"sweetfb_hz=10 asked for 10 presents/s and got 0.74"), so pre-0207 hz=1
(T23) ran at 0.0738 presents/s and hz=10 (T26/T27) at 0.738/s — while C1
(hz=1 on 0207) runs at a real 1.0/s: **13.5× faster than T23, 1.35×
faster than T27**. And keep_on=1 was ALSO present in T23 (the "worked
after power press" boot), so a C1 positive cannot be attributed to keep_on
alone, nor to the present rate alone.

Pre-registered readout (interpretation fixed BEFORE the boot):

| C1 outcome | reading |
|---|---|
| bottom-edge swipe unlocks | **some C1 delta fixed it** — 0207's present-rate fix is the leading alternative to keep_on. Control: A (0207 + T27 cmdline, keep_on absent, true 10/s): A positive + C1 positive → the 0207 stack is sufficient; A negative + C1 positive → keep_on (or the synthetic key) is the delta |
| swipe dead, taps react | **consistent with** the guard model (system-gesture path gutted by the 0202 masks) — NOT confirmation; 0202 bundles host-state with the masks, so the mask-only discriminator is 0208 (stop setting the child DidUpdateMask) on the same 0207 stack. A/B carry the same masks and would predictably fail the same way |
| swipe dead, taps dead too | guard guts everything; same 0208 conclusion, stronger |

Historical correction this implies: boots.md's T26 verdict ("10 Hz present
did not make gestures work") actually tested 0.74 presents/s, not 10/s
— the 10 Hz premise was never tested pre-0207 (HANDOFF_2026-11-29c
already knew T27 ran at 0.74 fps; the boots.md row overstates it).

Either way the harvest readout after C1 is the same: re-harvest userdata,
decode the new boot, count `ignoring subevent` vs the swipe window, and map
the new UUID into §1's table.

## 6. Reproduction kit (all committed)

- `work/parse-timesync.py <timesync-file>` — boot records (uuid, BootTime).
- `work/map-tracev3-uuids.py <timesync> <persist-dir>` — file→UUID scan.
- `work/extract-tree.py <img-path> <outdir>` — recursive image extraction
  (uuidtext/dsc re-extract: `HFSX_IMAGE=work/harvest-2026-11-30/userdata.img
  python3 work/extract-tree.py /private/var/db/uuidtext
  work/harvest-2026-11-30/decode-inputs/uuidtext`).
- `work/bucket-drops.py <jsonl> <boot_offset_ns> [needle]` — 10 s buckets +
  windows.
- `work/extract-analysis.py <in.jsonl> <out.jsonl>` — needle filter (stream
  it: `./uparse <la-dir> | python3 work/extract-analysis.py /dev/stdin out`).
- `work/timeline.py <jsonl> <offset_ns> <out>` / `work/overlay.py <jsonl>
  <offset_s>` — merged timelines / touch-vs-drop-vs-ignore overlays.
- Boot offsets (ns): T21c 30400195000, T22 30386136000, T23 30398031000,
  ring70 30389410000, T25 30386518000, T26 30392034000, T27 30380591000.
  **T29: no timesync → offset 0 and scale ×3125/6 (§8.1)**; full decode
  `analysis/t29.jsonl` (not committed).
- Derived artifacts (NOT committed, on disk):
  `work/decode-2026-12-07/analysis/{t21c,t22,t23,ring70,t25,t26,t27}.jsonl`
  + `timeline-*.txt` + `overlay-*.txt`; logarchive symlink dirs
  `/tmp/opencode/la{21c,3940,40}` (volatile — rebuild per §0.5).

## 7. Review pass (2026-12-07): refutation attempt + verification battery

An independent reviewer (opencode/deepseek-v4.1-flash-free#max, review
subagent) was asked to refute §1–§5. Its environment exposed no shell, so
its pass was document-level only; its verdicts: C1–C4 UNVERIFIABLE
(document-coherent), C5 WEAKENED (bucket-level ecological inference), C6
HOLDS, C7 WEAKENED ("VERIFIED end to end" overclaim), C8 WEAKENED (the
627.65-sleep-vs-635-drops tension; "one drop per touch() call" false as
stated), C9 UNVERIFIABLE but decision-critical — plus six note-internal
issues (span citations, the §4 bucket-list mis-citation, the 4-of-7 sample,
the unlabeled T21c user report, the missing ring70 boot-args anchor).

Every executable item was then run by the main session; results folded
into the sections above:

1. timesync re-parse: 44 records, last-7 order + offsets confirmed (§0.1).
2. `cmp -n 4194816` ring66 vs ring67 and ring68: **rc=0** — full ring
   content identical; `cmp -l` shows all diffs ≥ byte 4194886 (dd tail)
   (§0.4). The reviewer's "first-diff proves nothing" objection is thereby
   met with whole-content proof.
3. harvest-2026-11-23 sizes vs 0x34–0x38: all five MATCH; the 11-23 harvest
   contains zero 0x39/0x3a files (§0.3).
4. Drop counts recomputed from the analysis extracts: 2863 / 2826 / 2126 /
   367 exact; bucket sums and window/gap consistency checked, including the
   T25 640-gap (inside a window, gaps < 20 s) and the T26 630→660 split
   (35.5 s > 30 s) (§2).
5. Touch→drop joins at the millisecond: +9 / +2 / +11 ms (§2).
6. T21c gate-open stretches counted: 90 touches, 0 ignores, 0 drops; T22's
   12 passers identified as bottom-edge swipe attempts (§2).
7. Counterexample hunt over every zero-drop touch bucket in the 0202+ boots:
   none found; the selftest-at-queue-open limitation recorded (§2).
8. **C9 verified from the image**: gzip@0x800 → 17,141,760 B blob;
   SWEETXNU @0x80000; cmdline @0x80048 = the 532 B T23 cmdline; 0202
   markers @0x1c1d89/0x1c1cab/0x1c1c69 and 0207 markers @0x1c113d/0x1c105a
   inside the payload; green kernel `dc0c3463…` on disk carries the 0202
   markers; no 0203–0207 patch touches UpdateMask; xnu.yml:380,385 asserts
   them at CI time (§5).

What remains genuinely open after the review: (a) whether the guard's path
is the only delivery path or a secondary one (UNKNOWN — needs disassembly
or the 0208 experiment); (b) the selftest-at-queue-open fate (§2 limitation);
(c) the T23 627.65-fade-vs-635-drops gate timing — the backlight-gate model
explains every bucket, but the exact backboardd predicate is not visible in
the logs (the 635 window proves the gate was open while digitizerEnabled
was NO — since 627.66 — which rules digitizerEnabled out as the gate and
leaves the backlight/fade state as the best fit).

### 7.1 Re-adjudication (2026-12-07, second pass)

The reviewer re-adjudicated against the executed battery: C1/C2/C3/C4/C6/
C7/C8 HOLDS (C2 with the "left evidence" wording fix — a silent panic boot
is invisible to ring AND timesync; C7 with the 0202-bundle caveat; C8 with
the fade timeline), C5 stays WEAKENED (the selftest-at-queue-open hole is
real and unresolvable from logs: T25 selftest 201.33 s vs notify-armed
209.0 s), C9's image subclaim HOLDS but its readout subclaim was REFUTED
as a clean attribution. The refutation is verified and accepted: 0207's
patch comment states the 26 MHz→1.92 MHz fix outright, so C1 (hz=1 on
0207) presents at 1.0/s — 13.5× T23's 0.0738/s and 1.35× T27's
0.738/s — and a C1 positive cannot be attributed to keep_on alone. The
A/B/pmkrep images were checked directly (same 0202+0207 markers, same
17,141,760 B payload) and §5's readout table replaced with the
pre-registered version above. The reviewer's fade-timeline check (T23:
factor 0 at 646.877 s, watchdog 651.749, Off completed 653.208 — 25.56 s
fade; the 635 s drops sit 7.3 s into the fade) is folded into §2. The
bottom line adopted: flash C1 (approved, cheap, contains the guard), read
it out ONLY through the pre-registered table, and treat 0208-on-0207 as
the mask-only discriminator if the swipe stays dead.

## 8. T29 (C1-1gb, 2026-12-07): the guard fires with the display on and the digitizer enabled

### 8.1 Provenance, decode, and the missing timesync

- Harvest `work/harvest-2026-12-07/` (67 persist files, 372 MB; raw pull
  14.7 GB userdata, sha `1415c08a…`, deleted after the tracev3 extraction —
  the raw is regenerable by re-pull, the payload is kept).
- Full decode `work/decode-2026-12-07/analysis/t29.jsonl`: **772,515 records**
  = **769,970 T29** (`608A4413EAF54D6A84188C3A7E0E2D6E`; 0x42 = 750,819,
  0x43 = 19,151) + **2,545 UNKNOWN** (`938EE6C0…`, 0x41 only). VERIFIED
  (per-UUID count over the whole file).
- T29's timesync record died with the raw userdata (the restored
  `meta/timesync` holds only `0000000000000002.timesync` = the 44 boots
  through T27). The decoder therefore prints **raw mach ticks**; true seconds =
  decoded × **3125/6 = 520.8333**.
- Scale anchor (VERIFIED): T29 trace `boot-args` at raw `0.078420697` ×
  3125/6 = **40.843750 s**, vs ring75 launchd
  `1969-12-31 16:00:40.844109` = **40.844109 s** — diff **0.36 ms**. (Ring
  timestamps are PST/UTC-8 on the 1970 epoch; uptime = timestamp − 16:00:00.)
- Scaled span **0.007–1193.174 s** (raw max 2.290895…), not the 2.29 s the raw
  field suggests.

### 8.2 Drops and ignores (scaled)

| path | count | windows (gap > 30 s) |
|---|---|---|
| `ignoring subevent with nonzero didUpdateMask` (guard) | **1757** | 906.474–959.740 (616), 1026.810–1079.240 (1000), 1144.350–1188.107 (141) |
| `ignoring touch event ((backlight dim/off))` (path 1) | **611** | 703.677–707.86 (61), 960.85–1016.92 (255), 1081.41–1091.59 (236), 1127.93–1133.69 (59) |

10 s buckets — drops: 900:115 910:144 920:94 930:93 940:111 950:59 |
1020:68 1030:63 1040:61 1050:361 1060:159 1070:288 | 1140:6 1150:24 1160:28
1170:19 1180:64. Ignores: 700:61 | 960:78 970:25 990:32 1000:79 1010:41 |
1080:195 1090:41 | 1120:24 1130:35. Bucket sums equal the totals exactly
(1757 / 611), VERIFIED.

EventStatistics accounting: wake1 (900–961) 586 events vs 616 drops; wake2
(1020–1081) 978 vs 1000; wake3 (1140–1193) 115 vs 141 — drops ≈ events
(1.02–1.23×), consistent with §2's "≥1 drop per child, one per subevent"
model, not one per collection.

### 8.3 The gate is the display, not `digitizerEnabled`

24 applied `UISensor mode changing to:` records. The ones that matter:

| time | score | digitizerEnabled | displayState | source / reason |
|---|---|---|---|---|
| 630.551 | 4108 | NO | off | SB + pocketTouches + backlight-off |
| 901.742 | 1 | **YES** | — | LockButton (synthetic power key at 900.204); reason `backlight-on` |
| 903.108 | 6 | YES | — | LockButton, NotificationDeviceWake; reason `backlight-on` |
| 960.529 | 8 | YES | on | double-click interval |
| 960.611 | 4108 | NO | off | LockButton (key at 960.422 toggles off) |
| 1020.788 | 1 | **YES** | — | LockButton (key at 1020.627 toggles on); reason `backlight-on` |
| 1080.938 | 8 | YES | on | double-click interval |
| 1080.946 | 4108 | NO | off | LockButton (key at 1080.831 toggles off) |
| 1141.107 | 1 | **YES** | — | LockButton (key at 1141.036 toggles on); reason `backlight-on` |

`displayState` is only written on the score-8/4108 rows; the actual on/off
state comes from the `Set Blanked` / backlight-factor records: `Set Blanked:
NO` at 904.326, factor 1 at 904.516; factor 0 at 960.611 and 1080.946; back on
at 1020.788 and 1141.107.

Every guard drop sits in a display-on stretch with **digitizerEnabled: YES**;
every path-1 ignore sits in a display-off stretch with digitizerEnabled: NO.
The synthetic power key (0x30 every ~60 s) is what toggles the display, and
the drops stop/start exactly at those edges. This is the strongest form of the
backlight-gate model so far: together with T23's drops at `digitizerEnabled:
NO`, T29's drops at `digitizerEnabled: YES` rule that field out as the gate in
both directions; the gate follows the display/backlight state.
Note the first touch after wake is at 906.246 (attention-service
`AWAttentionEvent … mask Digitizer`), 0.23 s before the first drop at 906.474.

### 8.4 Ring75: the user's swipes are in every drop window

Ring75 is the T29 ring (99 `touch 0 down` lines). It has 11 synthetic
power-key down lines alternating usage 0x30 (power) and 0xe9 (volume-up)
every ~30.104 s. The five 0x30 events match the trace's PearlEventFilter
PowerButton times to ≤5 ms: 900.204 / 960.422 / 1020.627 / 1080.831 /
1141.036 s. Fit `t(N) = 870.106 + 30.104·N` (N = 1…11; N = 11 → 1201.246 s).
Interpolating ring lines between these 30 s anchors (INFERRED, ±a few s)
gives:

| trace window | ring touch downs | bottom-edge-ish | first/last ring touch |
|---|---|---|---|
| DROP1 906.47–959.74 | **22** | 13 | 906.65 / 959.45 |
| DROP2 1026.81–1079.24 | **28** | 17 | 1029.00 / 1076.50 |
| DROP3 1144.35–1188.11 | **18** | 3 | 1147.33 / 1186.43 |
| IGN2 960.85–1016.92 (display off) | 12 | — | — |

The first real touch after powerkey 1 is ring line 3410 `640,1919 edge` at
**905.89 s**, 0.58 s before the first drop. The D2 touches are the dense
bottom-edge drag cluster (`530,1919`, `621,1919`, `510,1919`, …); the D1 and
D3 windows mix edge drags with mid-screen taps/drags (`466,1252`, `543,839`,
`107,284`), and the guard drops those too.

**The selftest question is resolved**: `selftest raw 2000,3000` is ring line
975, at the touch-service open, thousands of lines before the first power key
and outside every drop window. The drop-window touches are the user's swipes
between the synthetic power keys, not selftest.

Caveat: T29's archive is userland-only (no kernel `SWEET HID: touch` lines), so
the join is window-level; the ring supplies coordinates and the trace supplies
the drops. The anchor chain is VERIFIED at the 0x30 events; the intra-window
interpolation is INFERRED.

### 8.5 The extra 0x41 boot (`938EE6C0…`) is a T27-image boot, not C1

- 2,545 records, 0.007–212.296 s, archive 0x41, **0 drops, 0 ignores**, zero
  touch reports (14 `irq` stats, `reports=0` through `reads=14000`, last at
  193.421 s).
- Boot-args are **byte-identical to T27's ring73 boot-args** (477 chars:
  `sweetfb_hz=10 … prapmk=1`, no `pratouchselftest`, no `a5fb_keep_on`, no
  `prapowerkey`). So it booted the 0206/T27 image (INFERRED from the cmdline).
  It is **not C1**: C1's 532 B T23 cmdline appears only in 0x42–0x43.
- It reached `exec SpringBoard` at 70.450 s and `exec backboardd` at 84.946 s
  (kernel exec lines) but has no SpringBoard/backboardd process records; 48
  `initialization failure` + 96 `exit(78)` lines from 116.286 to 209.284 s.
  It stalled before UI/touch.
- Provenance (date, trigger, whether it is the user's first 12-07 attempt) is
  UNKNOWN. The earlier "likely an earlier C1 attempt" is **refuted** by the
  cmdline; it is an undocumented T27-image boot between T27 and T29.

### 8.6 Reading

- C1's outcome is the pre-registered **swipe-dead** branch of §5: the guard
  fired (1,757 drops) and the swipes were swallowed. Whether taps reacted is
  UNKNOWN (user did not report).
- The timeline strengthens the gate model: drops only while the display is on;
  when the synthetic power key turns the display off the same touches become
  path-1 ignores; when it turns on again the guard drops again.
  `digitizerEnabled: YES` during all three drop windows rules it out as the
  gate.
- The 0202 masks remain the prime suspect, but 0202 still bundles the host-state
  advertisement with the masks. The mask-only discriminator is **0208 on the
  0207 stack — proposed, not approved**.
- New for the 0208 design: the drops are not confined to system gestures; D1/D3
  contain mid-screen taps/drags that the guard also drops. 0208 must be read on
  both edge swipes and plain taps.

## 9. T30 (0208 mask-only, 2026-12-08): the guard is gone; the gate is the display state

### 9.1 Provenance, decode, and the recovered wall-clock

- Harvest `work/harvest-2026-12-08/` (userdata.img sha `9671ae0f…793ab`
  re-verified, 14,684,258,410 B; raw DELETED after extraction — space directive).
  Extracted: Persist 68 files / 397,478,240 B (T30 = **0x44**, 7,936,880 B, the
  only new archive), timesync (5,296 B = **47 boots** — superset of the Nov-30
  4,960 B file), uuidtext 449 files / 150,950,962 B incl. dsc 31.
  `work/harvest-2026-12-07/persist` KEPT (T29's only tracev3 copy).
- Full decode: **444,042 records** (0x44 only), 11,523 needle-kept →
  `analysis/t30-analysis.jsonl` (3.2 MB; streamed via
  `uparse | extract-analysis.py`, no big intermediate).
- **Wall-clock RECOVERED** (lost on T29): timesync boot#47
  `da44092a9590495cb77c551cf96a1a2f`, boottime 30,398,523,000 ns, timebase
  3125/6 — the decoder's anchor works, no ×3125/6 manual scaling needed.
  Uptime = Time − 30.398523 s. Anchor (VERIFIED): backboardd internal stamps
  match the computed wall clock to ~0.01 s (embedded "900.20239" vs 900.198 at
  the first key notification @869.80 uptime). Span 0.15–1176.05 s.

### 9.2 The two drop classes (the 0208 readout)

| class | T29 | T30 | reading |
|---|---|---|---|
| `ignoring subevent … didUpdateMask` (the guard) | 1,757 | **0** | 0208's mask removal took effect — NEAR-AUTOMATIC, proves the patch applied, not causation |
| `ignoring touch event ((backlight dim/off))` | 611 | **151** | PERSISTS (no collapse to 0 — the readout's expected shape). The 611→151 delta is user-activity dependent (the readout itself says so): T30's user had working windows, T29's user touched against a fully closed gate. Sender 0x100000129 in all 151 |

All 151 ignores sit in display-OFF stretches; **zero** in ON stretches
(overlay below). The suppression mechanism is now visible in the trace:
`canceling events for suppression reason: backlight dim/off` +
`<BSCompoundAssertion> (SuppressTouches-100000129) acquire` @600.18 s — before
that acquire the same touches were DELIVERED (contacts tracked) and the UI
still stayed inert on the blanked display; after it, everything is ignored.

### 9.3 The gate model, refined — `digitizerEnabled` tracks the display 1:1

32 `UISensor mode changing to:` records (91 sensor-mode records total). The
score-4108 SpringBoard assertions (`SB + boot`, `SB + backlight-off`,
`idle timer`, `pocketTouches`) carry `digitizerEnabled: NO` + `displayState:
off` + `digitizerMode: tapToWake` + `multitouchHostStateKeys: (WakeOnTap…)`.
Wake records: score 1/6 `digitizerEnabled: YES` + `display: on` (LockButton /
NotificationDeviceWake sources).

| uptime (s) | score | dig | disp | source / reason |
|---|---|---|---|---|
| 314.33 | 4008 | NO | — | backboardd launch |
| 366.47–366.50 | 4108 | NO | off | SB + boot → SB + backlight-off (the boot latch) |
| 512.69 | 4108 | NO | off | SB + backlight-off + pocketTouches |
| 518.97 | 1 | YES | on | powerreq n=3 arg=1 (boot-time cycle; backboardd baseline wins) |
| 582.28 | 4108 | NO | off | SB + pocketTouches + backlight-off |
| 609.87 | 4108 | NO | off | SB + backlight-off (powerreq n=4 arg=0 @608.29) |
| 873.39 | 1 | YES | on | press #1 wake (powerreq n=5 @873.38; lockUI @870.13; NotificationDeviceWake @874.24/882.38) |
| 930.11 | 4108 | NO | off | press #3 sleep (ScreenSleepCoordinator LockButton; score-8 YES @930.10 is 10 ms transient) |
| 990.28 | 1 | YES | on | press #5 wake (unlockUIFromSource:LockButton @990.21) |
| 1050.61 | 4108 | NO | off | press #7 sleep |
| 1110.68 | 1 | YES | on | press #9 wake |
| 1170.93 | 4108 | NO | off | trace ends in an OFF stretch |

Touch overlay (140 kernel touch transitions in the trace — the 141st `SWEET
HID: touch` match is the `touch registered` line @0.19 s; ring has 145, delta 5
is a trace/ring log-level difference, INFERRED): **105 in ON stretches
(delivered — the user reached home), 33 in OFF stretches (UI inert)**, 2 = the
selftest pair @254.65 s (`1079,1919` clamp fingerprint, inside a boot-time ON
cycle). The user's first burst @589.26–599.87 (kernel `touch 0 down at 291,1858`
/ `514,1919 edge` / `597,1919 edge` — the bottom-edge swipes) was delivered but
inert; the SuppressTouches latch @600.18; ignores @603.30–608.68. Refinement of
the boots.md outcome row's "18 pre-key": ring76 NR<3430 = 18 transitions = 2
selftest + 16 user (real coords, last at line 2519).

**This refines §8.3**: T29's "drops at digitizerEnabled YES" was the MASK guard
(the 0202 Will/DidUpdateMask writes — gone in T30). With the guard removed,
T30 shows the remaining gate follows the DISPLAY STATE exactly: touches are
ignored iff the userland display is off, delivered iff on. `keep_on=1` holds the
kernel FB on but cannot touch this — the gate is upstream of FB power (the
handoff's §4 candidate (ii) is deprioritized on data; (iii) the sensor-mode /
wake-path fix is the real lever).

### 9.4 The dead handshake (the (iii)-design input)

SpringBoard's assertions advertise `digitizerMode: tapToWake` +
`multitouchHostStateKeys: (WakeOnTap…)`, and backboardd carries the
tapToWake machinery (`send tapToWake to…` / `received tapToWake` strings,
digitizer-gate note §1b) — but ring76 shows ZERO host-state keyvalue pushes
(TouchDetectionMode only; T23 re-confirmed with the 0202 advertisement +
accept-net live). The handshake never starts, our service never advertises the
WakeOn* keys (0202 publishes only ScreenOn / DigitizerSurfaceCovered /
PocketTouchesExpected), and a touch during display-off has no wake path.
Wake sources observed WITHOUT a key: NotificationDeviceWake only (needs a
notification; this port has no network). T31 (keyless) is the census of that.

## 10. T31 (0208 keyless, 2026-12-08): the wake-source census is ZERO — the crutch is 100% mandatory

### 10.1 Provenance and decode

- Harvest `work/harvest-2026-12-08-t31/` (userdata.img sha `857bcbd4…`,
  14,684,258,410 B, `harvest done` + sha in the log; raw DELETED after
  extraction — payload kept). Extracted: Persist 70 files (T31 = **0x45**
  10,462,224 B + **0x46** 1,268,264 B), timesync 5,408 B = **48 boots**,
  uuidtext 449 files / 150,950,962 B (byte-identical count+size to T30's —
  T31 added no new log strings; plausible: its log lines reuse known strings).
- Decode: **917,398 records** (0x45+0x46), 5,930 needle-kept →
  `analysis/t31-analysis.jsonl` (1.1 MB; streamed).
- T31 = boot#48 `e6f0e6fc80974171919f2e6a01be09a7`, boottime 30,383,864,000 ns,
  timebase 3125/6; uptime = Time − 30.383864; span 0.15–1236.24 s (~20.6 min).

### 10.2 The census (the (iii)-design input)

| readout | T31 | reading |
|---|---|---|
| `ignoring subevent` drops | **0** | 0208 applied (near-automatic) |
| `ignoring touch event ((backlight dim/off))` | **215** | the user's burst, all in OFF stretches |
| **LockButton wakes** | **0** | no synthetic key — none exists (the only 'lockbutton' hit is the SOS-config line @536.74, not a wake) |
| **NotificationDeviceWake** | **0** | T30 had several; T31 had none — no notification woke the device |
| mode changes | 7 (T30: 32) | a quiet boot: no keys → no toggle churn |

Mode timeline: gate latched @344.40 (`SB + boot` → `SB + backlight-off`, 4108
NO/off); boot-time ON cycle powerreq n=3 ON@525.38 → brief score-1 YES window
525.38–611.10 → re-latch @611.10 → **no wake for the remaining 625 s**. Touch
overlay: 14 trace transitions (ring: 20 — delta 6 = log-level, INFERRED):
selftest @240.78 + the user's 12 @1161.34–1230.98 (swipes `571,1891 edge →
109,501 edge`, taps `517,1302`, two-finger `1052,1860`+`1079,1858`) — **ALL
inside the OFF stretch (611.10–end)**. The user's burst came ~550 s AFTER the
last ON window; they never touched during one.

### 10.3 Reading

The pre-registered prediction (T31-KEYLESS-READOUT §1) is confirmed in full:
**keyless = no wake source = touch dead from the first interactive moment.**
With no keys and no notifications, the only wake paths left are userland's own
boot-time powerreq cycles (not user-controllable) or a fix that makes TOUCH
itself wake the device — tap-to-wake, the dead handshake (§9.4). So the choice
is: the real power key (T32, pending user observation) as the user-controlled
wake source, or (iii) the sensor-mode/host-state fix. The boot-time ON windows
preceding the lock-screen render (READOUT §1 refinement) hold: no interactive
moment ever coincided with an ON window.

## 11. T32 (0208 + real power key, 2026-12-08): the real key wakes — via the Siri path, with idle-sleep prevention

### 11.1 Provenance and decode

- Harvest: **the new selective tool's first live run** — `work/diag-2026-12-08-t32`
  (522 files / 562,814,882 B; 565,030,912 B of device reads in 75.6 s =
  25.99× less than the 14.7 GB pull; manifest sha `9c4a7a32…`; NO full-pull
  tax, NO raw image). T32 = **0x47** (2,649,672 B).
- Decode: **77,638 records**, 5,566 needle-kept → `analysis/t32-analysis.jsonl`
  (1.4 MB). T32 = boot#49 `340a8013cdd644ac842ee17c88e0fddd`, boottime
  30,392,788,000 ns, timebase 3125/6; span 0.15–795.05 s (~13.3 min).

### 11.2 The wake (the decisive window)

| uptime (s) | event |
|---|---|
| 418.74 | gate latches: `SB + boot` → `SB + backlight-off` (4108 NO/off) |
| 577.11 | boot-time ON cycle (powerreq n=3, score 1 YES) |
| 621.72 / 649.16 / 655.86 | OFF re-latches (powerreq n=4 OFF @654.53) |
| **661.57** | **press 1 wake: `unlockUIFromSource:Siri (SBUIUnlockOptionsTurnOnScreenFirstKey: 1, screenWasOff:YES)` + powerreq n=5 arg=1 + `SWEET FB: display on`** |
| 661.58 | mode → score 1 YES on; SB asserts score-0 `backlight-on, digitizerEnabled: YES` |
| **661.71** | **`Prevent idle sleep reasons: { backlight }` / `Now preventing system idle sleep.`** |
| 662.75 / 677.72 | NotificationDeviceWake ×2 (score 6 YES) |
| 672.12–672.50 | the boot's ONLY backlight-ignore window (21 ignores, 0.38 s — a brief post-wake backlight dip, cause UNKNOWN) |
| 795.05 | trace ends: **no idle re-latch in the 133 s after the wake** |

Touch overlay (32 trace transitions; ring: 54 — 22 lost at the IOLog→trace
bridge under the burst, INFERRED): selftest @285.76; **4 OFF-window
transitions @624–625 (pre-press, delivered-but-inert — the T31 pattern)**;
**26 ON-window transitions @661.58–791.38 (post-press, DELIVERED — continuous;
edge swipes `604,1912 edge`, `618,756 edge`, taps included)**. Guard drops 0.

### 11.3 The new mechanism detail — and what stays UNKNOWN

The pmk press wake is attributed to the **Siri source**, NOT LockButton
(T30's synthetic-key path produced `lockUIFromSource:LockButton` /
`unlockUIFromSource:LockButton` / `wake source: LockButton`; T32 has ZERO
LockButton records). It arrives with `Now preventing system idle sleep` —
which is why T30's ~60 s idle re-latch did NOT happen here (the display held
on → touch ran continuously → the user's "continuous" report). A Siri scene
did flash @713.76–714.23 (registered + invalidated in 0.47 s — no
network/mic, Siri cannot function). WHY the Siri attribution (press-hold
duration → the assistant path? the pmk injection shape vs the synthetic one?)
is **UNKNOWN** — the effect is confirmed (wake + digitizer on + idle-sleep
prevention + 26 delivered transitions + user report).

The 0205 hold/watchdog-up quirk (T27 precedent): press 2 logged hold flags
0x20/0x10 (ignored) + a watchdog-injected up, and produced NO powerreq — a
held press's release may not complete the toggle. Short presses toggle
cleanly. Known, not fixed here (one variable per boot).

### 11.4 Reading

**The real power key is a working, user-controlled wake source.** The wake
gate is no longer a blocker: touch works continuously after a physical press
(T30 reached home via the same wake class; T32's 26 delivered transitions
include edge swipes — delivery confirmed, home not re-reported). What remains
is a known limitation: **no tap-to-wake** (the (iii) host-state/WakeOn*
handshake is still dead — it is the only path to wake-without-a-key) and the
0205 hold quirk. Per the operator, the workstream pivots to performance:
T33 = the GPU selftest boot (work/GPU-BRINGUP-PLAN.md §3), `sweetfb_hz` 1→60
queued behind it (work/PERF-BACKLOG.md).
