#!/usr/bin/env python3
# step0_timing.py - read-only: date every touch transition with the SMP
# cal= anchors and pair each finger's down with its up, so a press-and-hold
# (Siri) is distinguishable from a flick (swipe) and the gap after each
# display-on is measurable.
#   python3 work/step0_timing.py work/ring73-full.txt
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'work/ring73-full.txt'
lines = open(path, 'rb').read().decode('latin1').split('\n')

RE_S = re.compile(r'^SMP .*\bcal=(\d+\.\d+)')
RE_T = re.compile(r'SWEET HID: touch (\d+) (down|up) at (\d+),(\d+)')
RE_F = re.compile(r'^SWEET FB: display (on|off)\r?$')

smp = []
for i, l in enumerate(lines):
    m = RE_S.search(l)
    if m:
        smp.append((i, float(m.group(1))))


def cal(i):
    if not smp:
        return None
    if i <= smp[0][0]:
        return smp[0][1]
    for (l1, t1), (l2, t2) in zip(smp, smp[1:]):
        if l1 <= i <= l2:
            return t1 + (t2 - t1) * (i - l1) / (l2 - l1)
    (l1, t1), (l2, t2) = smp[-2], smp[-1]
    return t2 + (t2 - t1) / (l2 - l1) * (i - l2)


disp = [(i, cal(i), l.strip().endswith('on')) for i, l in enumerate(lines)
        if RE_F.match(l)]

ev = []
for i, l in enumerate(lines):
    m = RE_T.search(l)
    if m:
        ev.append((i, cal(i), int(m.group(1)), m.group(2),
                   int(m.group(3)), int(m.group(4))))


def prior_disp(t):
    p = [d for d in disp if d[1] is not None and d[1] <= t]
    return p[-1] if p else None


print('== %s: %d SMP anchors, %d touch transitions, %d panel events'
      % (path, len(smp), len(ev), len(disp)))
print('\n== panel events ==')
for i, t, on in disp:
    print('  L%-6d %8.1fs  %s' % (i + 1, t, 'on' if on else 'off'))

print('\n== down -> up pairs (per finger) ==')
down = {}
for i, t, f, d, x, y in ev:
    if d == 'down':
        down[f] = (i, t, x, y)
        continue
    if f not in down:
        print('  orphan up finger %d L%d %s' % (f, i + 1, t))
        continue
    di, dt, dx, dy = down.pop(f)
    dur = t - dt
    dist = ((x - dx) ** 2 + (y - dy) ** 2) ** 0.5
    vel = dist / dur if dur > 0.001 else 0.0
    kind = 'HOLD' if dur >= 0.8 else ('flick' if dist >= 300 else 'tap/short')
    pd = prior_disp(dt)
    gap = ('%.1fs after panel-%s' % (dt - pd[1], 'on' if pd[2] else 'off')) \
        if pd else 'no panel event'
    print('  %s  L%-5d->L%-5d  %5.2fs  %6.0f px  %7.0f px/s  %4d,%4d -> %4d,%4d  %s'
          % (kind, di + 1, i + 1, dur, dist, vel, dx, dy, x, y, gap))
for f in sorted(down):
    i, t, x, y = down[f]
    print('  unterminated down finger %d L%d %8.1fs %d,%d' % (f, i + 1, t, x, y))
