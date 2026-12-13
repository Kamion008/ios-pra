# RESUME PROMPT - paste at the start of the next session

Resume the iOS-on-PRA-LX1 port. Read AGENTS.md, then HANDOFF_2026-12-13.md
(repo root; the full session state) and the operator rules (HANDOFF §7).
Repo root = `/home/kamion008/Ai/ios/ios-pra`.

State in one line: the GPU read returns a synchronous external abort
(FSC_SYNC_EXT_ABORT = the G3D domain is OFF, not a mapping fault); the LPM3
mailbox send path works but LPM3 never acks (mode 0x41); display
sweetfb_hz=60 was mixed (smoother on the lock screen, laggier after).

Immediate task, in order:
1. Decide the next boot: (a) the display 30 Hz retry (HANDOFF §4.1, cheap,
   one cmdline variable: sweetfb_hz=60 -> 30 + sweetfbtime=1) or (b) the LPM3
   protocol work (HANDOFF §4.2): finish the vendor-source research first (no
   phone needed), then write 0215 and boot it.
2. Re-read HANDOFF §3 before any GPU experiment - the corrected decode is
   authoritative ("translation fault level 0" is RETRACTED).
3. Check the device: `adb devices -l` (PRA-LX1 via PRA_SERIAL only; a Pixel
   is also attached sometimes - NEVER flash or touch it). p27 holds T38
   (`out/pra-xnu-0214-1gb-lpm3ev.img`, sha `2ec70d1f...`) as of the handoff.
4. Package/flash/ring-pull/harvest per HANDOFF §5: record every boot in
   `work/boots.md` BEFORE flashing (with a pre-registered readout that must
   be able to fail), verify the image (sha256, ADT 0x40000000, cmdline,
   markers), commit with subject `pra: ...`, push master.
5. One variable per boot. After each boot: ring (`cmp` first) -> analyze ->
   record -> next experiment. Stop only for a physical action, a user-only
   observation, a missing credential, the same step failing twice, or the
   goal.
