# Boot A changes dated by the kernel's own cal= anchors (read-only)

Companion to `STEP0-AUDIT.md` section 3. It re-answers the "did a touch wake the
panel in T25/T26/T27" question with the SMP calendar anchors instead of the
poll census (the census drifts by up to 438 s in ring64 and cannot date a
gesture; the SMP anchors are `clock_get_calendar_microtime` and step in
~120 s sample increments).

Method: each `SMP <proc>... cal=T` anchor dates every ring line between it and
the next anchor. A line is dated T0 + fraction of the anchor interval, so a
change that lands 5 lines after an anchor is quoted as T0..T0+~1 s and never as
a fabricated tenth of a second. The parser is `work/dated2.py`; raw output is
`work/dated2-out.txt`.

        python3 work/dated2.py work/ring73-full.txt 'powerreq|notified|display (on|off)|TouchDetectionMode|key 0x30|touch 0 down'

## ring73 = T27 (keep_on absent; the boot where the swipe was reported dead)

| line | anchor window | event |
|---|---|---|
| 1304 | 120.7 s | `powerreq n=1 arg=1` / `display on` (boot-time: userland has not asked for sleep yet) |
| 1410 | 120.7 s | `powerreq n=2 arg=0` / `display off` / **`power change notified (off=1)`** |
| 1690 | 120.7-240.7 s | first `TouchDetectionMode = 254` write |
| 2177 | 240.7 s | `powerreq n=3 arg=1` / `display on` / **`notified (off=0)`** |
| 2183 | 240.7 s | `TouchDetectionMode = 1` (backboardd re-arms after the on) |
| 2378 | 240.7 s | `powerreq n=4 arg=0` / `display off` / **`notified (off=1)`** |
| 2361 | 240.7 s | `TouchDetectionMode = 254` |
| 2955 | 240.7 s | `key 0x30 down` + `PRA pmk: power key down` (physical press - who? user/ring-writer) |
| 2975 | 240.7 s | `powerreq n=5 arg=1` / `display on` / **`notified (off=0)`** |
| 2980 | 240.7 s | `TouchDetectionMode = 257` |
| 3055 | 240.7 s | `TouchDetectionMode = 257` |
| 3095 | 240.7 s | `TouchDetectionMode = 254` |
| 3099 | 240.7 s | `TouchDetectionMode = 1` |
| 3118 | 240.7 s | **first real bottom-edge touch after the wake**: `touch 0 down at 563,1919 edge` |
| 3139 | 240.7 s | last `TouchDetectionMode = 1` of the ring |
| 3340 / 3354 / 3388 / 3416 / 3571 | after the last anchor (852.2 s) | the remaining bottom-edge downs |

The order is the ring's, and it is the same ring order as `ring72`'s (0d): the
panel off, the sensor write, the **PONKEY press**, the panel on, the sensor
re-arm, and only then a bottom-edge touch. So in T27 there *is* a wake, and it is
a **key** wake (`key 0x30` / `PRA pmk` at line 2955) - not a touch wake; the first
bottom-edge touch follows the re-arm by 143 ring lines, not the other way round.
T27's swipe therefore died **after** a successful re-arm, which is the exact
opposite of the T23 "no re-arm at all" story and makes the idle-timer/re-arm
hypothesis untenable as T27's cause.

What T27 does differ in: the panel cycle is 0203's **fade**, not T23's blank.
`powerreq n=2` at 1410 -> `display off`, and there is no `display on` until the
key at 2975 (a ~1.5 k-line blank), then `powerreq n=4` at 2378 blanks again and
the key at 2975 turns it back on. So the user has to press a key for every
transition, and on each transition backboardd re-arms the digitizer but **the
UI still does not accept the touch**. That is now a plain
backboardd/Gate event-consumption fact, not a power or sensor-mode fact.

## ring72 = T26 (same kernel, same cmdline family as T27, selftest on)

The ring72 SMP anchors only cover 120-906 s, and the last bottom-edge touches
(3429-3906) are past the last anchor. The dated part still shows the identical
sequence: off (1520) -> on (2186) -> off (2824) -> on (2853) with
`TouchDetectionMode` writes after every on, and the touch stream continues.
There is no touch-caused `powerreq` line in the dated part.

## What this means for Step 2

The "touch wakes the panel" discriminator in Step 2 is **dead**: in every boot
where 0203 applied (T25/T26/T27=T71-T73) the panel wakes are key wakes, per the
rings. The remaining live question is the one the audit has been circling:
backboardd re-arms the sensor after every wake (VERIFIED by the
`TouchDetectionMode` writes on T26/T27 after each `powerreq` on), the kernel
delivers and drains the touch collections (VERIFIED since T16), and the UI still
does not consume them **in the 0203-applied boots**. In the 0203-refused boots
(T21c/T23) the user says it does consume them after a power press. The only
difference between those two states that the ring still shows is the panel
power request path itself: `applied=0`/`keep_on` vs `applied=1`/`off`.

That narrows the next experiment to an honest binary, and it is not the two
timebase boots alone:

- **C = T23 cmdline on the green kernel** (`a5fb_keep_on=1 sweetfb_hz=1`):
  reproduces the working era exactly, on a kernel that has 0207. If C's swipe
  works, the port is green *only while the display-off request is refused*, and
  the fix is 0203-side (the notification/read-back must not change the power
  state backboardd sees until the panel has really blanked). If C's swipe is
  dead too, then the "it worked in T23" memory is wrong and the bug predates
  0203.
- Only after C is read is Boot A (`sweetfb_hz=10`, no keep_on bin) informative
  for the swipe. A's value is the timebase measurement either way.

I have packaged C as `out/pra-xnu-0207-t23cmd-keepon-green.img`
(`sweetfb_hz=1 a5fb_keep_on=1 ... prapmk=1`, no `sweetfbtime`) but I have
**not** flashed anything. Which one to flash first is the user's call, not mine.
