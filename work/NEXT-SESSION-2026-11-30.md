# NEXT-SESSION-2026-11-30 — standalone continuation prompt

You are continuing the PRA-LX1 iOS port at /home/kamion008/Ai/ios/ios-pra
(Huawei P8 Lite 2017, Kirin 655, device `<PRA serial>`, TWRP 3.5.2_9-0).
AGENTS.md rules bind: kernel-side only; flash p27 only and only with a
readback match; never touch p30/p32, bootloaders, recovery, modem, persist, EFS
or BOOT; always boot with pralog=1 praloglba=794623; cpus=8 needs explicit
approval; commit subject `pra: ...`; push master; no AI footers.
Show the exact flash command and get explicit approval before any flash.

## Read first

1. `HANDOFF_2026-11-29c.md` — written after the 2026-11-29 Step 0 audit. It is
   the shortest complete statement of where the swipe bug stands, and it
   supersedes `-29b` (and `-29a`, which is already marked superseded).
2. `work/STEP0-AUDIT.md` §0a — the withdrawn-analysis note. **Do not re-run
   the poll-census dating that `-29b` asked for.** It is invalid; the evidence
   is in that §.
3. `AGENTS.md` — mechanics only. Its "READ FIRST" line still names
   `HANDOFF_2026-11-23d.md`, which is stale; the latest handoff is
   `HANDOFF_2026-11-29c.md`.

`HANDOFF_2026-11-29b.md` should be kept as history (the 0207 patch write-up and
the guard-path bug are correct there), but its Step 0 analysis and Step 2 boot plan
are superseded by `-29c`.

## State at the start of this session (VERIFIED)

- **Master `2ec46ad`**, clean push CI. Run **46275666698** is `success` on every
  build-job step; artifact sha256 is
  `dc0c3463bef3e6fab4d0b1d5053e352ff1bdd1adbcab23637439caed11bbab81`
  (17,224,752 B). Both 0207 markers are in it; the old `26 MHz timebase`
  string is gone.
- **`out/ci/kernel.development.pra` is that green kernel** (it was replaced
  during this session; `-29b`'s `3589647e...` was the RED run 46273505816).
  `out/ci-green/kernel.development.pra` is a second copy. A fresh
  `gh run download` `cmp`s byte-identical.
- **The phone is in TWRP right now** (adb `recovery`, TWRP 3.5.2_9-0, battery 100%). p27 still carries T27. A Pixel (`61031JEA319230`) is also
  attached; always pass `PRA_SERIAL`/`-s`.
- **Four 0207 images are packaged and on disk, none flashed:**
  `out/pra-xnu-0207-fb10-fbtime-green.img` (c4eea295…, 491 B cmdline),
  `out/pra-xnu-0207-fb0-fbtime-green.img` (70bc97d4…, 490 B),
  `out/pra-xnu-0207-t23cmd-green.img` (187dda4f…, 532 B),
  `out/pra-xnu-0207-pmkrep-green.img` (3a0e0fff…, 521 B).
  All 6,041,600 B, all pass the packager's 11-critical-args gate, all carry
  both 0207 markers.
- **Nothing has been booted this session.** No ring74 exists. T28/T29 in
  `work/boots.md` are still unwritten.

## What the audit settled (do not re-litigate)

| finding | where |
|---|---|
| The swipe bug is **not** kernel delivery: collection built, `edge` flagged, 236 B, mapped, notified, drained (`head==tail`, `drop=0`) in every ring since T16 | `work/STEP0-AUDIT.md` §0d, rings 64/66/72/73 |
| **No touch has ever woken the panel.** Every `powerreq on` follows a `SWEET HID: key 0x30` / `PRA pmk: power key down`, in T25/T26/T27 | `work/STEP0-AUDIT.md` §3, `work/dated2-out.txt` |
| The display-off experiment is **T21c/T23 = refused** (5/30 keep_on lines nobody counted) vs **T25/T26/T27 = applied** (0 keep_on, `applied=1`). Not "started at T27". | `work/STEP0-AUDIT.md` §0d |
| `edge` is set from the **down** point only, band 48 px, compiled `fLogicalH = 1920`; the outermost row is 1919, so any bottom-edge start qualifies. The flag is right; whether userland consumes it is not a kernel question. | `SweetHID.cpp:502-505`, `:437-440` |
| The coordinate path is full range: y 0..1919, x reaches 0 and 1079, no `-1,-1` since 0194. Coordinate-range suspects are dead again. | ring72/73 touch lines |
| The T27 ring **does** have `TouchDetectionMode` re-arms after the wake (240.7 s anchor block, lines 2980-3139), and the last bottom-edge batch is after them and still does not unlock. "Missing re-arm" is not the T27 explanation. | `work/dated2-out.txt` |
| The 11-22 tracev3 has **no idle-timer wake record**; the only `digitizerEnabled: YES` records carry `changeSource: LockButton`, and the idle-timer records are backlight-off. The "swipe works early, then the idle timer kills it" story is unsupported by the archive on disk. | `work/STEP0-AUDIT.md` §0f, `work/digitizer-gate-2026-11-22.md` |

Still hypothesis (do not state as fact): that the T23-era swipe ever worked as
a *finger* gesture; that the `keep_on` split causes the dead swipe; that Gate
rejects the collection for a shape reason; the exact pmap panic text.

## The decision the user owes

Packaging is done but **no kernel has been approved for flashing**, and the
choice is a real fork in what we learn. Recommended in this order:

**1. C1 = `out/pra-xnu-0207-t23cmd-green.img` (the cheap discriminator).**
T23's exact cmdline on the green 0207 kernel: `a5fb_keep_on=1`,
`sweetfb_hz=1`, `prapowerkey=900 prakeyevery=30`, `pratouchselftest=1`,
`pratouchdbg=1`. If the swipe unlocks here but not in A, the panel-power split
is the cause and 0203's notification contract needs the fix (the
`DisplayPowerOff` read-back and notify() must not let the display VC latch
off when it has not really blanked). If it is dead here too, the "worked once"
memory was the power press, and no kernel-side patch will bring the swipe
back — go to the harvest.

**2. A = `out/pra-xnu-0207-fb10-fbtime-green.img`** (T27 cmdline +
`sweetfbtime=1`). The timebase measurement, independent of the swipe. Expects
`SWEET FB: panel 1080x1920 off 0,0 logical 1080x1920 dotpitch 424` once, then
`SWEET FB: present avg <N> us over 100` every 100 presents.

**3. B = `out/pra-xnu-0207-fb0-fbtime-green.img`** — only after A's
`present avg` is read. hz=0 is the 16.67 ms floor, so B is a subtraction, not a
measurement on its own.

**4. pmkrep** is a convenience (T21c's wake cadence on the green kernel), not
diagnostic. Skip unless A/C1 both need the synthetic wake to reproduce.

One flash per session is the rule; do not bundle A and C1.

## If the user says "get the tracev3 instead"

`tools/pra_harvest_userdata.sh` is now committed and resumable. Land it on
`/home`, **not** `/tmp` — the previous 14.68 GB image took `/tmp` to 93%:

    mkdir -p work/harvest-2026-11-30
    PRA_SERIAL="$PRA_SERIAL" PRA_USERDATA_DEV=/dev/block/mmcblk0p58 \
        sh tools/pra_harvest_userdata.sh work/harvest-2026-11-30

Then 7z the HFS+ volume, find `private/var/db/diagnostics/Persist/*.tracev3`
post-dating 2026-11-23, and run the same decode as
`work/harvest-2026-11-23/extract.py` for `BKSHIDUISensorMode`,
`digitizerEnabled`, `source: "idle timer"`, and any `digitizer:` routing line.
The question to answer: in a boot where the panel really slept, does
backboardd/SpringBoard log a *touch* wake attempt, and is it rejected? That is
the userland half no kernel ring can see.

## Recording the boot (protocol)

1. Show the exact command, wait for approval:
   `PRA_SERIAL="$PRA_SERIAL" bash tools/pra_flash_skip.sh out/pra-xnu-0207-t23cmd-green.img`
2. Battery ≥ 25% (it is 100% in TWRP now); the script writes p27 only, at
   368 MiB = LBA 753664, and refuses to reboot on a readback sha mismatch.
3. One flash, one boot, one ring pull. `cmp` against `work/ring73.raw`
   **before** reading anything; a differ at byte 17 is a new boot.
4. Add the new row to `work/boots.md` with: image sha256, cmdline length,
   ring raw sha256, `cmp` result, and the verdict. Do not fold it into T27.
5. If the boot panics, the ring is still the panic evidence; pull it before
   re-flashing. T27 is still recoverable from `out/pra-xnu-0206-1gb-fb10.img`.

## Housekeeping that is still owed

- `HANDOFF_2026-11-29a.md`: add a one-line SUPERSEDED banner at the top (it
  still claims 0206 fixed the geometry and 0193 is live).
- `README.md`: it still points at `HANDOFF_2026-11-28a.md` and
  `work/NEXT-SESSION-2026-11-28.md` as "the active handoff"; update the pointer
  to `HANDOFF_2026-11-29c.md` / `work/NEXT-SESSION-2026-11-30.md`, and fix the
  Touch row's "real power button so no synthetic key" line (the T25 rings show
  the synthetic pair still ran; T26/T27 ran `prapmk` only).
- `work/boots.md`: the T27 row says "3 physical power presses ... hold bits
  0x20/0x10"; ring73 has 3 key downs but only 2 down lines plus a watchdog up,
  i.e. one press was swallowed. Correct the count or note the watchdog.
- `work/NEXT-SESSION-2026-11-29.md` is untracked and stale (the previous
  prompt); delete it or move it under `work/archive/`.
- The `work/ring*.raw` rings stay untracked by design. Do not commit userdata
  images or rings.

## Commit shape for this session (if any commit is made)

- One `pra: handoff 2026-11-29c - the Step 0 audit ...` commit carrying the two
  files this session created (`HANDOFF_2026-11-29c.md`,
  `work/NEXT-SESSION-2026-11-30.md`), the audit docs
  (`work/STEP0-AUDIT.md`, `work/STEP0-dating.md`, `work/steps02.md`,
  `work/dated2-out.txt`), the read-only helpers (`work/dated.py`,
  `work/dated2.py`, `work/ring64-swipe-audit.py`, `work/step0_timing.py`), and
  the now-committed `tools/pra_harvest_userdata.sh`.
- **Do not commit** `out/`, the images, the rings, `work/harvest-*`, or
  anything carrying the serial. `out/` is gitignored; the images are
  reproduce-by-packaging.
- Push master, no AI footer.

## The one-line summary for the next agent

The swipe never reached Gate in any boot we can prove; every panel wake we
have was a power-key press; the kernel half is healthy and has been for 13
patches; so either C1 shows the T23-refused-power split is the cause, or the
next real evidence has to come from a userland tracev3 pulled in TWRP — not
from another kernel patch.
