# RESUME PROMPT — paste this at the start of the 2026-12-08/09 session

Resume the iOS-on-PRA-LX1 port. Read HANDOFF_2026-12-08.md (repo root) FIRST —
it has the full session state: the T30 result (0208 mask-removal unblocked
DELIVERY — home screen reachable — but the wake/sensor-mode gate still latches
touch to the power-key window), the completed harvest + resume/decode pipeline
(§1), the wake-gate experiment candidates (§4), the build/package/flash commands
+ verbatim cmdline (§5 and HANDOFF_2026-12-07 §7.6), and the operator rules (§7).

Immediate task = the §1 resume pipeline, in order:
1. Harvest is COMPLETE: `work/harvest-2026-12-08/userdata.img` = 14,684,258,410
   B, sha256 `9671ae0ffd54b1693b5e31fbf46f354fdbd449e06ae01b56b9ba0cb8354793ab`,
   log ends `harvest done` + the sha. **Do NOT re-run the harvest** — it pulls the
   whole partition in ONE `dd … >>` and appends, so a re-run would corrupt the
   finished image. The raw is LEFT ON DISK (108 G free); go straight to extraction
   (HANDOFF §1.2: extract Persist + any missing timesync/dsc/uuidtext, THEN delete
   the raw). The phone was in TWRP; ring76 is already pulled and safe.
2. Extract the decode directories (the raw is COMPLETE): Persist tracev3 with
   `HFSX_IMAGE=work/harvest-2026-12-08/userdata.img python3 work/extract-tree.py /private/var/db/diagnostics/Persist work/harvest-2026-12-08/persist`,
   plus `timesync`/`dsc`/`uuidtext` if not already on disk; THEN DELETE the
   14.7 GB raw userdata (operator space directive) — only after everything the
   logarchive needs is extracted; keep `work/harvest-2026-12-07/persist` until
   the new one verifies.
3. Rebuild the decode logarchive (`/tmp/opencode/uparse` survived — verify; the
   `la*` dirs were wiped; per `work/logparse/README.md`; dsc+timesync may need
   re-extracting from the phone).
4. Decode the T30 boot: count `ignoring subevent` drops (expect ~0 = 0208's
   guard effect), backlight `ignoring touch event ((backlight dim/off))` drops
   (expect ~611-class PERSIST = the wake gate), and the `BKSHIDUISensorMode`
   digitizerEnabled/displayState records around the power-key presses; map the
   boot UUID into `work/decode-2026-12-07/UUID-T-MAPPING.md` §1; recover
   wall-clock (the timesync record died with T29's deleted raw).
5. Tracker update (AUTO — this boot reached userspace): verify cli.mjs sha256
   `3a9e6fa3…` before running; boot=`works`, touch stays `in-progress` (swipe
   works but is wake-gated/intermittent).
6. Decide the wake-gate experiment from the decoded sensor-mode data (§4), NOT
   guesses: (i) KEYLESS boot (0208, `prapowerkey`/`prakeyevery` removed — the
   deliverable test), (ii) drop `a5fb_keep_on=1` (T23's test), (iii) a
   sensor-mode/digitizerEnabled fix. Build/package/flash accordingly
   (`PRA_DRAM_MB=1024` MANDATORY — 1408 panics, T28; record the T row in
   `work/boots.md` BEFORE flashing).

Flashing is PRE-APPROVED — do it without asking, but verify the image sha256 and
record it in boots.md first. Never flash the Pixel 61031JEA319230; PRA only, p27
only, via `tools/pra_flash_skip.sh`. After the flash the phone reboots into XNU
and you cannot observe it — STOP and ask me: (a) did a bottom-edge swipe unlock /
reach the home screen, (b) do taps react AND is touch continuous or still
wake-gated/intermittent, (c) put it back in TWRP so you can pull ring77 + harvest
+ decode (§6).

Operator rules (full text §7): label every claim FACT/INFERENCE/UNKNOWN; readouts
must be able to FAIL — "guard drops go to zero" is near-automatic and only proves
the patch applied, swipe/tap behavior is the ONLY informative signal, and a dead
swipe does NOT exonerate the mask+advertisement combination; hard gates needing my
explicit yes = media uploads, release posts, deleting non-regenerable data;
disk/RAM are tight — no big intermediates, delete the raw userdata right after
extraction, keep /tmp minimal (a restart already wiped /tmp/opencode/la* once);
tracker cli.mjs sha256 `3a9e6fa3…` (re-verify before running), updates auto unless
a boot panics before userspace, media always ask; serials via PRA_SERIAL env only,
never in git (NOTE: HANDOFF_2026-12-07.md §2 already has a committed serial — a
pre-existing violation, flagged for scrubbing, do NOT add new instances); commit
subject "pra: ...", push master, no AI footers. Do not restate plans or narrate
tool calls — decide once and act. After each boot: analyze the logs, record
boots.md + tracker, decide the next experiment, and iterate. Stop only for a
physical action, a user-only observation, a missing credential, the same step
failing twice, or the goal (swipe works AND home screen reachable AND touch is
NOT wake-gated/intermittent — T30 reached home but touch is gated, so the goal is
not cleanly met).
