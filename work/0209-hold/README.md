# 0209-hold — the second discriminator, NOT for the auto-apply dir

`0209-pra-hoststate-revert.patch` is the FULL revert of 0202 (back to the
post-0201 state for SweetHID.cpp + IOHIDEventService.h). It is an
ALTERNATIVE to `xnu/patches/0208-pra-hid-mask-disable.patch`, not a
sequence: CI applies every `NNNN-pra-*.patch` in `xnu/patches/` in order,
and 0209's pre-image is the post-0202 bytes, which 0208 changes — both in
the dir at once would fail 0209's apply and trip the zero-skip guard.

Decision tree (HANDOFF_2026-12-07.md §6, work/0208-READOUT.md §5):

- T30 (0208) swipe WORKS  -> mask was the cause; do NOT build 0209.
- T30 (0208) swipe DEAD   -> swap 0209 in for 0208 and build it as T31.
- both dead -> 0202 is not the cause; look elsewhere (0203/0205/0207,
  cmdline, deeper).

The patch header carries the base-safety proofs and the 4-step SWAP-IN
procedure (including the xnu.yml assert edits the swap requires: the five
0202/0208 marker asserts must become absence asserts or a green 0209 build
fails Verify).

Verification state (2026-12-08): git apply --check + patch -p1 --fuzz=0
--dry-run pass on a fresh post-0202 tree; post-0209 SweetHID.cpp is
byte-identical to the recorded work/0202/SweetHID-pre0202.cpp; 0209+0202
round-trips byte-identical to both post-0202 files; the unpatched donor
tree is refused.
