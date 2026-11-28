# Next session prompt — 2026-11-28

Copy the block below into a new session. It is written to stand alone.

---

You are continuing the PRA-LX1 iOS port at `/home/kamion008/Ai/ios/ios-pra`
(Huawei P8 Lite 2017, Kirin 655, device `57U7N17912003349`, TWRP 3.5.2_9-0).

Start by reading, in this order: `HANDOFF_2026-11-28a.md`,
`work/claim-0206.md`, `work/claim-0205.md`, and the last three rows of
`work/boots.md` (T25-T27). `AGENTS.md` rules bind: kernel-side only, flash
p27 only and only with a readback match, never touch p30/p32, bootloaders,
recovery, modem, persist, EFS or BOOT, always boot with `pralog=1
praloglba=794623`, `cpus=8` needs explicit approval, commit subject
`pra: ...`, push master, no AI footers.

## Where we are

The phone was flashed at 19:52 with `out/pra-xnu-0206-1gb-fb10.img`
(sha256 `d8097bf17e9b1df374cc015c37130002a86b874511cb0ba52c07ef7f1cb4e468`,
cmdline 477 B, `pratouchselftest` removed) and was booting when the previous
session ended. 0206 fixes the 1125x2436 display fiction that shifted
`present()` by 22/258 px and skewed the digitizer to 78.8% of vertical travel.

Real power button (0205, PMIC PONKEY at window 0x6c0) is confirmed working by
the user. 10 Hz present (`sweetfb_hz=10`) did not fix gestures, which is what
produced the geometry diagnosis.

## Task 1 — the 0206 verdict (do this first)

1. Ask the user whether the device reached the lock screen, and what it looks
   like: flush with the panel edges, or still shifted up-left with a dead
   strip at the bottom? Then ask them to swipe up from the very bottom edge
   and report whether it unlocks.
2. Get the ring: put the phone in TWRP and run `tools/pra_readlog.sh`, which
   writes `work/ring73.raw` and `work/ring73-full.txt`. Record the sha256 in
   `work/boots.md` as the T27 outcome.
3. Judge with claim-0206 K4: UI flush + swipe unlocks = geometry fix good,
   move on. UI flush + swipe still dead = geometry necessary but not
   sufficient; next suspects are `fEdge`/`kIOHIDDigitizerEventFromEdgeTip`
   and the event masks in `SweetHIDTouch::touch()`, then backboardd routing.
   UI still shifted = 0206 did not take effect; check the ring's boot args
   and the kernel sha before anything else.

## Task 2 — find out whether the panel or CA is the frame-rate wall

One boot, no new patch: rebuild the image with `sweetfb_hz=0` (present on
every vsync) keeping the rest of the cmdline identical. If the UI becomes
noticeably smoother, the 10 Hz panel cap was a large part of the lag; if it
does not, CA's software raster is the wall.
Then add the `sweetfbtime=1` instrumentation (microseconds inside
`AppleCLCD::present()`, logged every 100 presents) so the ~8.3 MB copy cost
is a number instead of a guess.

## Task 3 — the approved resolution path

Report a smaller display to iOS (start with 750x1334, iPhone 8 geometry) and
upscale in `present()` to the 1080x1920 panel. CA then rasters 1.0 Mpx
instead of 2.07 Mpx. Required pieces: separate `fDispW/H` (reported) from
`fPanelW/H` (physical); an upscaler in `present()`; `SweetHID`'s hardcoded
`0..1079` clamp and `fLogicalW/H` following the reported size; consistent
screen-size answers through MobileGestalt/loginwindow so iOS does not
letterbox. Verify the touch is still 1:1 on the reported display.

## Task 4 — remove the human from the loop (highest throughput win)

One manual TWRP visit, then from adb: `ls -l /dev/block/by-name`, locate
`misc`, dump its first 1 KiB, write an Android BCB with the `boot-recovery`
command, `reboot`, and observe whether LK boots TWRP without any key held.
If yes, write `tools/pra_cycle.sh` that does: XNU -> BCB -> reset -> TWRP
-> `adb` dd of the new p27 -> readback verify -> `adb reboot`. If the BCB is
ignored, test the LK failsafe fallback (deliberately panicking kernel -> does
LK land in eRecovery by itself?), and only then consider a hardware key rig.

## Task 5 — housekeeping

- Add the 0206 startup markers (`SWEET HID: logical WxH`, `SWEET FB: panel
  WxH off X,Y`) so geometry verdicts are readable from the ring.
- Refresh `README.md`'s status table: power button works, display geometry
  fixed, touch pending the 0206 verdict; the 2026-11-23 blockers are stale.
- Record the pmap panic from `vm_compression_limit=366080` + `write_pte_fast`
  in `work/boots.md` if it is still undocumented.

## Do not re-litigate

- The 1x1 rect, `events:0`, and event-shape theories (refuted by probe).
- The 1125x2436 fiction: keep the UI at 1080x1920 or go smaller through the
  resolution path; never re-adopt a larger logical display on this panel.
- `a5fb_keep_on=1` (lies about display power), `sweetfb_native=1` (redundant
  after 0206), and `pratouchselftest=1` as a diagnostic (one-shot only).
- CPU frequency/policy changes as a "performance" fix before the panel and
  CA numbers exist.

## Long poles, only if the user asks

GPU (Mesa/panfrost for Mali T830, `0171-pra-gpu-consolidated.patch`), audio
(Hi6402), Wi-Fi (Hi1102), cellular (Balong). All are months-scale; reference
intel is in `HANDOFF_2026-11-28a.md`.

