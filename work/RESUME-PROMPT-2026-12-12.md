# RESUME PROMPT — paste this at the start of the 2026-12-12/13 session

Resume the iOS-on-PRA-LX1 port. Read HANDOFF_2026-12-12.md FIRST (repo root) —
it has the full session state: T32 (touch WORKS via the real power key, tracker
touch=works), T33 (the GPU's first boot PANICKED at its first MMIO read), 0210
(page-grained GPU map) written + CI building, and the selective harvest tool
that retired the 14.7 GB pull. Then AGENTS.md and the operator rules
(HANDOFF_2026-12-12 §7).

Immediate task = the §1 resume pipeline, in order:
1. Check CI run 49003464596 (0210) with `gh run view 49003464596 -R
   Kamion008/ios-pra`. If green: fetch the kernel (`gh run download
   49003464596 -R Kamion008/ios-pra -n xnu-kernel`), verify SHA256SUMS and the
   marker asserts (0202/0207/0208/0205 + the new `PRAGPU: map page`). Never
   trust green CI without the asserts.
2. Package T34 = the 0210 kernel + the T33 558 B cmdline
   (`prapmk=1 pragpu=1 pragpu_pa=0x31000000 pragpu_selftest=1` + the rest), 
   `PRA_DRAM_MB=1024` MANDATORY. Verify the image sha256 + ADT 0x40000000 +
   markers, record the T34 row + readout in work/boots.md, commit, then flash
   (pre-approved; p27 only; never the Pixel; PRA_SERIAL env only).
3. After the flash the phone is unobservable: STOP and ask the user to wait
   ~3 min, then return to TWRP (a frozen screen after ~3 min IS the fault
   branch: force power off → TWRP).
4. On the TWRP return: ring80 (`cmp` vs ring79 first), selective harvest
   (`tools/pra_harvest_diag.py`), decode, and read the T34 branch
   (work/T33-GPU-READOUT.md §5): `PRAGPU: map page` lines + present-up +
   `GPU_ID 0x830 … -> OK` = the GPU works → rendering integration;
   map-page prints but page 0 still faults = → the LPM3 IPC power/clock path;
   `GPU not up` = read the printed reason.
5. Then the queued slices, one variable per boot: sweetfb_hz 1→60
   (work/PERF-BACKLOG.md), tap-to-wake backlog (iii).

Operator rules (full text HANDOFF_2026-12-12 §7): label every claim
FACT/INFERENCE/UNKNOWN; readouts must be able to FAIL; hard gates needing an
explicit yes = media uploads, release posts, deleting non-regenerable data;
disk/RAM tight (delete big intermediates, keep /tmp minimal); tracker cli.mjs
sha256 re-verify before running, updates auto unless a boot panics before
userspace, media always ask; serials via PRA_SERIAL env only, never in git;
commit subject "pra: ...", push master, no AI footers. Do not restate plans or
narrate tool calls. After each boot: analyze the logs, record boots.md +
tracker, decide the next experiment, iterate. Stop only for a physical action,
a user-only observation, a missing credential, the same step failing twice, or
the goal.