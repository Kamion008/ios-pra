#!/usr/bin/env python3
# dated.py - read-only: print the kernel uptime (SMP <proc> cal= anchors,
# piecewise-linear interpolated) and the last touch-poll census (reads/100 s)
# for every ring line matching a regex.
#   python3 work/dated.py work/ring73-full.txt 'powerreq|display off'
import re
import sys

path = sys.argv[1]
pat = sys.argv[2] if len(sys.argv) > 2 else 'powerreq|display (on|off)|power change notified'
lines = open(path, 'rb').read().decode('latin1').split('\n')

smp = [(i, float(re.search(r'\bcal=(\d+\.\d+)', l).group(1)))
       for i, l in enumerate(lines) if l.startswith('SMP ') and 'cal=' in l]
cen = [(i, int(re.search(r'reads=(\d+)', l).group(1)))
       for i, l in enumerate(lines) if 'irq lo/hi=' in l and 'reads=' in l]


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


def rad(i):
    r = [n for j, n in cen if j <= i]
    return r[-1] if r else None


for i, l in enumerate(lines):
    if re.search(pat, l):
        c = cal(i)
        r = rad(i)
        print('L%-6d cal=%7.1fs reads/100=%7s  %s'
              % (i + 1, c if c is not None else -1,
                 ('%.1f' % (r / 100.0)) if r is not None else '?',
                 l.strip()[:110]))
