# RESUME PROMPT - paste at the start of the next session

Resume the iOS-on-PRA-LX1 port. Read AGENTS.md, then HANDOFF_2026-12-13b.md
(repo root; the full session state) and the operator rules (HANDOFF §7).
Repo root = `/home/kamion008/Ai/ios/ios-pra`.

State in one line: GPU reads abort because the G3D domain is OFF; LPM3 never
acks (MODE 0x41); 0215 now unmasks LPM3's mailbox interrupt as the
one-variable test; the local Linux XNU build works (CI remains canonical).

Immediate task, in order:
1. Recommended next boot: **T40 = 0215 LPM3-IMASK unmask**
   (`out/pra-xnu-0215-1gb-lpm3imask.img`, sha `561c6e74…`, kernel `d376ca33`
   from CI 49052799986). Readout in HANDOFF §4.1 - it can fail three ways.
   The **T39** 30 Hz display retry (`out/pra-xnu-0212-1gb-fps30.img`,
   `0ed9a7b5…`) is a separate one-variable boot.
2. Attach the PRA-LX1 and export `PRA_SERIAL` for any device step.
   `adb devices -l` first: a Pixel is often attached - NEVER flash or touch it.
3. Re-read HANDOFF §3 before any GPU experiment (the corrected decode is
   authoritative; "translation fault level 0" is RETRACTED).
4. Package/flash/ring-pull/harvest per HANDOFF §5: record the T row in
   `work/boots.md` BEFORE flashing with a pre-registered readout that must be
   able to fail; verify the image (sha256, ADT 0x40000000, cmdline, markers);
   commit with subject `pra: ...`; push master.
5. One variable per boot. After each boot: ring (`cmp` first) -> analyze ->
   record -> next experiment. Stop only for a physical action, a user-only
   observation, a missing credential, the same step failing twice, or the
   goal.
