# CLAIM: 0206 — present and touch on the panel AppleCLCD really has

Session 2026-11-28. Patch: `xnu/patches/0206-pra-fb-native-geometry.patch`
(commit `0dc33e8`). CI 46177106495 green; kernel sha256
`12a9f03f8e5f57437df8022127e47abeab09b8f28fda813e6fe391de9e1d897a`;
image `out/pra-xnu-0206-1gb-fb10.img`, sha256
`d8097bf17e9b1df374cc015c37130002a86b874511cb0ba52c07ef7f1cb4e468`, 6,041,600 B,
cmdline 477 B, flashed to p27 with a matching readback (T27, verdict pending).

K1 (VERIFIED, source): THE DISPLAY FICTION. `SweetFramebuffer::start()`
adopted the 1125x2436 logical display whenever the loader framebuffer was
merely smaller than it: `if (!native && fWidth <= SWEET_FB_LOGICAL_W &&
fHeight <= SWEET_FB_LOGICAL_H)`. PRA's loader framebuffer is 1080x1920, so
`fLogicalW/H` became 1125/2436 and `fOffX/fOffY` = 22/258. `present()` then
does `dx -= fOffX; dy -= fOffY` on every layer and clips to the panel: the
whole UI is copied 22 px left and 258 px up, the right 22 columns and the
bottom 258 rows of every surface are never shown, and the panel's last 258
rows keep stale pixels. The path has no scaler (per-layer `memcpy` only), so
nothing absorbs the difference. 0206 makes the adoption exact (`==`), so on
this panel the offsets are 0 and the copy is 1:1.

K2 (VERIFIED, source + arithmetic): THE TOUCH FICTION, same cause.
`SweetHIDTouch` normalised the digitizer into the same lie: `fLogicalW=1125`,
`fLogicalH=2436`, `fOffX=22`, `fOffY=(2436-2400)/2=18`, and
`ny = (y + fOffY) / fLogicalH`. The event carries a fraction of the
*believed* display, and iOS maps that fraction onto the 1080x1920 surface CA
really draws, so the effective pixel is:

    y_eff = 1920 * (y + 18) / 2436 = 0.788*y + 14
    x_eff = 1080 * (x + 22) / 1125 = 0.960*x + 21

Every vertical position is compressed to 78.8% of travel and lifted by ~390
px at the bottom edge (a finger at y=1919 is reported at ~1527). A tap on a
large icon still lands on the icon — which is why touch "worked" — but a
drag loses its start point, and no bottom-edge gesture (unlock, home, app
switcher) can begin, because the touch never starts inside the home-indicator
zone. NOTE: ring72's 205 `SWEET HID: touch` lines print the PRE-normalisation
panel values (500,1919 / 488,1918 / 27,1090 -> up 344,142), so the log looks
healthy while the injected event was skewed. Do not use that log line to
argue the mapping was fine.

K3 (VERIFIED, three-way): patch applies at `--fuzz=0` on top of 0001..0205,
`git apply --check` clean, CI 46177106495 SUCCESS, kernel sha above, image
sha above matching the on-phone readback.

K4 (FALSIFIER, pending): after T27 boots, (a) the UI must be flush with the
panel edges again — no dead strip at the bottom, no up-left shift — and (b) a
swipe that starts on the home indicator must unlock. If (a) holds and (b)
still fails, the geometry was necessary but not sufficient, and the next
suspects are the digitizer EventMask/edge flags and backboardd's routing,
not the coordinates.

K5 (NOTE): 0206 prints no marker of its own — the adopted geometry is
silent, so a verdict cannot be read from the ring alone. A follow-up should
IOLog `SWEET HID: logical WxH` and `SWEET FB: panel WxH off X,Y` once at
startup. (ring72 predates the patch and therefore has no such line.)

K6 (NOTE): the digitizer Geometry properties (SurfaceWidth/Height 68/121 mm)
and the hardcoded `x` clamp (0..1079) are untouched. The clamp is correct
for this panel but is a latent trap for the resolution path (a smaller
*reported* display must either scale the clamp or move it to fLogicalW-1).
