# UUID→T# mapping, drop buckets, and the didUpdateMask guard verdict — 2026-12-07

Session-0 deliverable for `HANDOFF_2026-11-30.md` §5 items 1–3. Host-side,
read-only on the phone (device found in TWRP, `adb recovery`, untouched).
Everything below is recomputed from the 2026-11-30 userdata harvest
(sha256 `08f6b6c028c46715f6a841bf5243db7d39980be9106c8029e16b048c1d30165a`,
re-verified this session) — the handoff's §4 drop table is reproduced exactly,
and its open questions are answered.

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
4. **Ring cmp**: `cmp ring66.raw ring67.raw` first differs at byte 4194886 and
   `cmp ring66.raw ring68.raw` at 4194885 — both **inside the 98-byte dd
   status text** at the tail (ring content = first 4,194,816 B). So ring67
   (pulled 11-23 19:45 UTC, the T24 panic window) and ring68 (pulled 11-28
   15:40 UTC) carry **zero new ring bytes**: T24 wrote nothing (panic before
   any flush) and no boot occurred between 11-23 19:45 UTC and 11-28 15:40
   UTC. VERIFIED.
5. **Decode**: `uparse` rebuilt per `work/logparse/README.md` (module cache
   copy + `timebase-3125-6.patch` — note the patch needs `-p1`, the README's
   `-p0` is wrong, fixed) against a logarchive dir of symlinks
   (Persist/ + timesync/ + dsc/ + uuidtext/ + root XX symlinks; uuidtext/dsc
   re-extracted this session with `work/extract-tree.py`, 445 files /
   148,560,010 B). Anchors: T27 (0x40) = **232,360 records, 0 unresolved,
   367 drops, uptime span 0.008–884.001 s, buckets 720:69 830:79 840:50
   850:28 860:91 870:48 880:2** — every number matches
   `HANDOFF_2026-11-30.md` §1/§2 exactly. VERIFIED.
6. **Uptime convention**: record `Time` is wall clock = epoch + BootTime +
   uptime; uptime = Time − BootTime (per-boot offsets in §7).

## 1. The mapping table (Session-0 task 1)

Boot order fixed by the timesync record order (#38 = oldest of the seven,
#44 = newest = T27) and cross-checked four ways (sizes, ring pulls, kernel
fingerprints in the traces, drop counts).

| # | boot UUID | archives | T# | image / kernel | cmdline fingerprint | drops (recomputed) | trace span / touches | user report / outcome |
|---|---|---|---|---|---|---|---|---|
| 38 | `9cff1565e3a141c19ac4e0523b934f2e` | 0x34–0x38 (5 files, 48.6 MB) | **T21c** | `dd8bb8c5…`, 0200 kernel (CI 45060007169) | 532 B: `a5fb_keep_on=1 sweetfb_hz=1 pratouchselftest=1 prapowerkey=900 prakeyevery=30` | **0** | 0–4209.2 s / 558 transitions | **touch worked, phone UNLOCKED into iOS** (user 11-22 19:5x–20:1x UTC); intermittent, correlated with the synthetic power pairs |
| 39 | `141ad405c9f74051b96acf9ffee5aa7f` | 0x39 (9.2 MB) | **T22** | `bd2ad84a…`, 0201 kernel `5b3aae40…` | T21c byte-for-byte | **0** | 0–1206.6 s / 27 transitions | no user touch report recorded; ring65 = the 0201 fork ladder |
| 40 | `3f053761342145d5872614bc2cb0888a` | 0x3a (9.6 MB) | **T23** | `383dd8d9…`, 0202 kernel `f4a5fb83…` | T21c byte-for-byte | **2863** | 0–1089.5 s / 183 transitions | "touch worked exactly as last time — only after a power-button press" (user 11-23) |
| 41 | `754f541f5d2d46398ac6dc7859812658` | 0x3b–0x3d (3 files, 24.8 MB) | **ring70 boot — UNDOCUMENTED** (image not recorded) | 0203 kernel fingerprint (`power change notified` ×3; 0204 indistinguishable) | trace+ring boot-args: `sweetfb_hz=1 … pratouch=1 pratouchreset=1 pratouchdbg=1 pratouchselftest=1`, **no keep_on, no prapmk, no prapowerkey/prakeyevery** | **0** | 0–1746.0 s / 9 transitions | none recorded; all 9 touches were backlight-ignored (§3) |
| 42 | `6c3e03a9da104c24b37d3836d406dba9` | 0x3e (6.2 MB) | **T25** | `out/pra-xnu-0205-1gb-keyless-pmk.img`, 0205 (CI 46171817761) | `sweetfb_hz=1 pratouchselftest=1 prapmk=1` | **2826** | 0–878.1 s / 189 transitions | "ok so it worked" — the REAL power button (user confirmed on phone) |
| 43 | `612ed904a4174e018319aa54bdc0497e` | 0x3f (3.6 MB) | **T26** | `out/pra-xnu-0205-1gb-pmk-fb10.img` `b8d3caa2…`, 0205 + hz=10 | `sweetfb_hz=10 pratouchselftest=1 prapmk=1` | **2126** | 0–922.8 s / 186 transitions | "swipes not taking, laggy" (user); ring72 shows a 5-transition cluster that "moved a bit" |
| 44 | `dbb0516275274adb8bbfaba16130b693` | 0x40 (4.4 MB) | **T27** | `out/pra-xnu-0206-1gb-fb10.img` `d8097bf1…`, 0206 (0206 patch SKIPPED in CI — T27 ≡ T26 code) | `sweetfb_hz=10 prapmk=1`, **no selftest** | **367** | 0–883.9 s / 193 transitions | lock screen reached, UI flush, bottom-edge swipes dead, **some taps reacted** (user 11-29) |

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

**Do the drops sit inside gesture windows or across all touch? — Across all
touch that reaches them.** The decisive fact (VERIFIED in every boot):
backboardd has **two mutually exclusive touch-rejection paths**, and drops
only occur on one of them:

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
  573,1846 …) were **backlight-ignored** (idle-timer sleeps at 627.65/652.95,
  `Backlight did complete update to state Off` at 653.21), hence no drops.
- T25: the 361.66 s anomaly is a **plain tap at 113,78** (not an edge, no
  Siri, before the first systemGestures rule at 562.9) — 2 drops (down+up
  collections). The guard is gesture-agnostic.
- T27: the 120–200 s touches predate the queue open (208.7 s) — never
  enqueued; the 380 s 4-finger touch was backlight-ignored (83 ignores at
  380.7–382.3); drops only at 725.3+ (gate open after the 707.7 ActiveOn).
- T21c: 558 transitions, 2012 backlight-ignores, **0 drops** — including
  gate-open stretches (650–660, 890–900, 1230–1280, 1350–1390, 1470–1500 s)
  where touches passed with no rejection at all. T22 likewise: 12 transitions
  at 1150–1169 s passed the gate (ActiveOn at 1111.34) with **zero drops**.

Drop cadence inside a window: one drop per `touch()` call at ~14 ms
(= the 10 ms input poll + processing), i.e. one per enqueued collection —
T27 window 1: enq 83→150 (+67) vs 69 drops; window 2: enq 152→436 (+284) vs
298 drops (multi-finger collections carry >1 child, hence drops ≥ enq
deltas). VERIFIED from the ENQ/TOUCH/DROP timeline correlation.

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

- In **every** drop-positive boot the first drop precedes the first Siri
  scene → Siri is not required.
- T25's first drop (361.7) precedes even the first logged systemGestures
  rule (562.9) → the guard does not wait for the observer's first rule push.
- T25's 361.66 drop is a plain mid-screen tap; T23/T27's windows contain
  taps and swipes alike. The guard fires on **every subevent that reaches
  it**, regardless of gesture type, position, or edge flag.
- The HANDOFF's "Siri/system-gesture windows" reading of T27 was a temporal
  artifact: the user only swiped while the screen was on, and the screen was
  on during the Siri sessions. The real gate is the **backlight state**
  (path 1 above), not the scene.

**The causal chain (VERIFIED end to end except the last step):**

1. 0202 (`xnu/patches/0202-pra-hid-hoststate-contract.patch`) sets a fixed
   nonzero `umask` (X|Y|Touch|Range|EventMask|Identity|Index|IsDisplayIntegrated)
   on **every finger child** and a nonzero `cumask` on the collection —
   `SweetHIDTouch::touch()`, "once, before first touch" marker at first use.
2. backboardd's guard (disasm @0x10006d288 per HANDOFF §3: reads the
   subevent's `kIOHIDEventFieldDigitizerDidUpdateMask`, nonzero → log 0xCD925
   + skip) then skips **every** subevent of **every** collection that gets
   past the backlight gate — on 0202+ kernels.
3. Pre-0202 kernels (T21c 0200, T22 0201) set no masks → the guard never
   fires even with the gate open (T22's 1150–1169 s touches; T21c's five
   gate-open stretches) → **0 drops, and T21c is the boot where the user
   unlocked the phone with touch**.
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

C1 (`out/pra-xnu-0207-t23cmd-green.img`) is still the right next boot, but
the hypothesis space is now three-way, and **C1's kernel (green 0207 stack)
contains 0202's masks** — so the guard is present in C1 exactly as in T23:

| C1 outcome | reading |
|---|---|
| bottom-edge swipe unlocks | panel-power split (keep_on) is the swipe cause; the guard is benign for swipes (primary delivery survives) |
| swipe dead, taps react | guard model confirmed (system-gesture path gutted by 0202 masks); panel-power is not the lever — the next move is a kernel-side mask experiment (e.g. 0208: stop setting the child DidUpdateMask, restoring T22 behavior), **not** A/B, which carry the same 0202 masks and would predictably fail the same way |
| swipe dead, taps dead too | guard guts everything; same 0208 conclusion, stronger |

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
- Derived artifacts (NOT committed, on disk):
  `work/decode-2026-12-07/analysis/{t21c,t22,t23,ring70,t25,t26,t27}.jsonl`
  + `timeline-*.txt` + `overlay-*.txt`; logarchive symlink dirs
  `/tmp/opencode/la{21c,3940,40}` (volatile — rebuild per §0.5).
