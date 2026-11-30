#!/usr/bin/env python3
# Step 0a read-only audit: date the T21c/T23 unlock evidence (Siri exec, AKS drive
# letters, display-state flares) and classify every reported touch transition as
# mid-screen vs bottom-edge, so "which input reached userland, and when" is a
# file:line answer instead of a recollection release.
#   python3 work/ring64-swipe-audit.py work/ring64-full.txt
# Read-only, no device access.
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'work/ring64-full.txt'
# Binary read + split('\n') so line numbers match grep -n: the ring carries
# lone \r bytes that text-mode universal newlines would turn into extra lines.
lines = open(path, 'rb').read().decode('latin1').split('\n')


def smp_anchors():
    smp = []
    for i, l in enumerate(lines):
        m = re.search(r'\bcal=(\d+\.\d+)', l)
        if m and l.startswith('SMP '):
            smp.append((i, float(m.group(1))))
    return smp


def make_clock(smp):
    def uptime(i):
        if not smp:
            return None
        if i <= smp[0][0]:
            if len(smp) < 2:
                return None
            rate = (smp[1][1] - smp[0][1]) / (smp[1][0] - smp[0][0])
            return smp[0][1] + rate * (i - smp[0][0])
        for (l1, t1), (l2, t2) in zip(smp, smp[1:]):
            if l1 <= i <= l2:
                return t1 + (t2 - t1) * (i - l1) / (l2 - l1)
        (l1, t1), (l2, t2) = smp[-2], smp[-1]
        rate = (t2 - t1) / (l2 - l1)
        return t2 + rate * (i - l2)
    return uptime


def ts(t):
    return '%8.1fs' % t if t is not None else '     ?  '


smp = smp_anchors()
clock = make_clock(smp)

TAGS = [
    ('exec Siri', 'EXEC-SIRI'),
    ('exec siriknowledged', 'EXEC-SIRIKN'),
    ('exec siriinferenced', 'EXEC-SIRIINF'),
    ('exec siriactionsd', 'EXEC-SIRIACT'),
    ('exec SiriTTSService', 'EXEC-SIRITTS'),
    ('exec com.apple.siri', 'EXEC-SIRISVC'),
    ('SpringBoard sel 40', 'AKS-SB40'),
    ('SpringBoard sel 35', 'AKS-SB35'),
    ('SpringBoard sel 8 ', 'AKS-SB8'),
    ('backboardd sel 79', 'AKS-BB79'),
    ('SWEET FB: display on', 'FB-DISPLAY-ON'),
    ('SWEET FB: display off', 'FB-DISPLAY-OFF'),
    ('SWEET FB: swap ', 'FB-SWAP'),
    ('A5XELTE FB: display-off', 'FB-OFF-IGN'),
]


def edge_class(l):
    if not l.startswith('SWEET HID: touch '):
        return None
    down = ' down ' in l
    up = ' up ' in l
    if not (down or up):
        return None
    m = re.search(r'\bat (\d+),(\d+)', l)
    if not m:
        return None
    x, y = int(m.group(1)), int(m.group(2))
    d = 'down' if down else 'up'
    where = []
    if y >= 1900:
        where.append('BOTTOM')
    if y <= 0:
        where.append('TOP')
    if x <= 0:
        where.append('LEFT')
    if x >= 1079:
        where.append('RIGHT')
    grp = '+'.join(where) if where else 'mid'
    return d, x, y, grp, l


print('== %d lines, %d SMP anchors, %d census lines =='
      % (len(lines), len(smp),
         sum(1 for l in lines if 'irq lo/hi=' in l)))
print('== milestone lines (SMP-interpolated) ==')
for i, l in enumerate(lines):
    for tag, name in TAGS:
        if tag in l:
            print('%s L%-6d %s' % (ts(clock(i)), i + 1, name))
            break

touches = []
for i, l in enumerate(lines):
    c = edge_class(l)
    if c:
        touches.append((i, clock(i)) + c)

print('\n== touch transitions by classification ==')
cnt = {}
for i, t, d, x, y, grp, l in touches:
    cnt[grp] = cnt.get(grp, 0) + 1
for k in sorted(cnt):
    print('%-10s %d' % (k, cnt[k]))

print('\n== first/last of every class ==')
seen = {}
for i, t, d, x, y, grp, l in touches:
    seen.setdefault(grp, []).append((i, t, d, x, y))
for k in sorted(seen):
    first, last = seen[k][0], seen[k][-1]
    print('%-10s n=%-4d first L%-6d %s %4d,%4d   last L%-6d %s %4d,%4d'
          % (k, len(seen[k]),
             first[0] + 1, ts(first[1]), first[3], first[4],
             last[0] + 1, ts(last[1]), last[3], last[4]))

print('\n== 30 s windows: touch n / bottom-down n ==')
W = {}
for i, t, d, x, y, grp, l in touches:
    if t is None:
        continue
    b = int(t // 30)
    W.setdefault(b, []).append((t, d, grp, i))
for b in sorted(W):
    ev = W[b]
    nd = sum(1 for e in ev if e[1] == 'down' and 'BOTTOM' in e[2])
    first = ev[0]
    print('%5d-%5ds  n=%-3d bottom_down=%-3d  first=L%-6d %s %s'
          % (b * 30, b * 30 + 30, len(ev), nd, first[3] + 1,
             ts(first[0]), first[2]))

print('\n== bottom-edge downs (y >= 1900), in order ==')
for i, t, d, x, y, grp, l in touches:
    if d == 'down' and 'BOTTOM' in grp:
        print('%s L%-6d at %4d,%4d %s' % (ts(t), i + 1, x, y, grp))

print('\n== first userland Siri-related exec ==')
for i, l in enumerate(lines):
    if 'exec Siri' in l or 'exec assistantd' in l:
        print('%s L%-6d %s' % (ts(clock(i)), i + 1, l.strip()))
        break
