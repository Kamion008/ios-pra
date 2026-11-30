# NEXT-SESSION-2026-11-30b — standalone continuation prompt

Repo `/home/kamion008/Ai/ios/ios-pra`, master `77b5ce3` + handoff commit.
Device PRA-LX1, TWRP 3.5.2_9-0 (adb `recovery`), battery 100%; Pixel
`61031JEA319230` also attached — always `-s $PRA_SERIAL`.
AGENTS.md binds: kernel-side only; flash p27 only via `pra_flash_skip.sh`
(readback match, 11 critical args, battery ≥ 25%); never p30/p32/bootloaders/
recovery/modem/persist/EFS/BOOT; no boot without `pralog=1 praloglba=794623`;
`cpus=8` needs approval; commit subject `pra: ...`; push master; no AI footers.

## Read first

1. `HANDOFF_2026-11-30.md` — this session's mining; the didUpdateMask
   comparison table (§4) and the UUID→T# mapping are THE open questions.
2. `HANDOFF_2026-11-29c.md` — the audit; C1/A/B decision and do-not-do list.
3. `work/STEP0-AUDIT.md` §0a — withdrawn poll census; do not re-run it.
4. `work/logparse/README.md` — rebuild the tracev3 decoder (uparse); /tmp is
   volatile, the module cache path is in the README.

## State (VERIFIED)

- Nothing flashed/booted; p27 still T27; no ring74.
- Harvest: `work/harvest-2026-11-30/userdata.img` (14,684,258,410 B,
  sha256 `08f6b6c028c46715f6a841bf5243db7d39980be9106c8029e16b048c1d30165a`).
- 64 Persist archives in `work/harvest-2026-11-30/persist/`; timesync, 120
  uuidtext, 29 dsc files harvested; T27 = `0x40`
  (uuid `dbb0516275274adb8bbfaba16130b693`).
- Decoder: `/tmp/opencode/uparse` (logarchive dir, optional substring filter);
  rebuild kit `work/logparse/`.
- T27 drops: 367 `ignoring subevent with nonzero didUpdateMask` (725.3–729.5 s:
  69; 830–881 s: 298), all display-on / digitizerEnabled YES / Siri-system-
  gesture windows. T21c (0x34–0x38): 0 drops.
- All-archives drops: `3f053761…` 2863, `6c3e03a9…` 2826, `612ed904…` 2126,
  `dbb05162…` 367, T21c/`141ad405…`/`754f541f…` 0.

## Session-0 tasks (read-only, do before touching the phone)

1. **Map boot UUIDs → T#.** For each of the six drop/archive UUIDs
   (`9cff1565…` T21c, `141ad405…`, `3f053761…`, `754f541f…`, `6c3e03a9…`,
   `612ed904…`, `dbb05162…` T27), use `work/boots.md` boot times, timesync
   anchors (`work/harvest-2026-11-30/meta/timesync/…timesync`, headers:
   `b0 bb 30 00`, uuid @+8, boottime ns @+32), and ring pull dates. Produce a
   table: UUID | T# | image | cmdline | drops | user report/swipe outcome.
2. **Bucket drops per 10 s** for the drop-positive boots (script over the
   decoded JSONL; T27 known: 720:69 830:79 840:50 850:28 860:91 870:48 880:2).
   Do drops sit inside gesture windows (Siri/system-gesture) or across all
   touch?
3. Decide: is the guard system-gesture-observer-only? Correlate with
   `EventDelivery` `systemGestures-Main` records and Siri sessions in the
   drop-positive boots.

## The one flash decision

`out/pra-xnu-0207-t23cmd-green.img` (sha256 `187dda4f…`, 6,041,600 B) — the C1
discriminator (T23's cmdline: `a5fb_keep_on=1`, `sweetfb_hz=1`,
`prapowerkey=900 prakeyevery=30`, `pratouchselftest=1`, `pratouchdbg=1`).
If the swipe works here: panel-power split is the cause (the 0202/0203
notify/DisplayPowerOff lever). If dead here: the "worked once" memory was the
power press; go to A (`…-fb10-fbtime-green.img`) for the timebase.

## Flash procedure (only after an explicit user yes to THIS command)

```
PRA_SERIAL=<serial> bash tools/pra_flash_skip.sh out/pra-xnu-0207-t23cmd-green.img
```

- Show this command first; get an explicit yes. The user's previous
  "flash is approved?" was a question, not approval.
- `pra_flash_skip.sh` verifies readback sha and the 11 critical args, then
  reboots into XNU. One flash per session — do not bundle C1 with A/B.

## After the boot

1. **Capture ring74** first: `tools/pra_readlog.sh`, `cmp` against ring73,
   save raw+text in `work/` (raw stays untracked).
2. **Harvest userdata again** to `work/harvest-2026-12-01/` with
   `tools/pra_harvest_userdata.sh` (land on `/home`, not `/tmp`). The previous
   14.68 GB image is safe to keep; do not delete it until the new one is
   verified.
3. Decode the new boot with `uparse` (Persist + timesync + dsc + uuidtext +
   top-level `XX → uuidtext/XX` symlinks). Record:
   - `ignoring subevent` count and windows (same vs zero vs changed);
   - `digitizerEnabled` / `UISensor` mode transitions;
   - the swipe window in ring74 vs the drop windows;
   - `BKSHIDUISensorMode`/`systemGestures` records (SpringBoard acceptance).
4. Update `work/boots.md` with the new T row (image sha, cmdline len, ring raw
   sha, cmp result, verdict). Do not fold into T27.
5. Revise the UUID→T# table and the drops table in `HANDOFF_2026-11-30.md`
   (§4/§5) with the new boot.

## If the boot panics

Ring74 is still the evidence — pull it before re-flashing. T27 is recoverable
from `out/pra-xnu-0206-1gb-fb10.img`.

## Safety

- Never flash p30/p32, bootloaders, recovery, modem, persist, EFS, BOOT.
- No serials in git; no userdata images/rings/Apple binaries in git.
- No touch/blink claims beyond what a log or the user's own report shows;
  label VERIFIED (file:line/command) / INFERRED / UNKNOWN.

## One-line summary

Decode made userland visible for the first time — backboardd rejects touch
subevents with nonzero DidUpdateMask in every later-era archive but not in
T21c; map UUID→T#, then flash C1 with a fresh harvest to separate the
panel-power split from the guard.