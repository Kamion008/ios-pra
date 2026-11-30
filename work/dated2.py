#!/usr/bin/env python3
# dated2.py - read-only, order-independent dating of ring lines from the SMP
# calendar anchors. Ring line order is NOT time order past the log cursor
# (IOLog fan-out), so dating is done against the anchor's *line number* only,
# and each line is reported with the anchor interval it falls in (lo..hi s).
#   python3 work/dated2.py work/ring73-full.txt 'powerreq|display (on|off)'
import re
import sys

path = sys.argv[1]
pat = sys.argv[2] if len(sys.argv) > 2 else 'powerreq|display (on|off)'

lines = open(path, 'rb').read().decode('latin1').split('\n')

anch = []
for i, l in enumerate(lines):
    m = re.search(r'^SMP (\S+)\[\d+\].*?\bcal=(\d+)\.(\d+)', l)
    if m:
        anch.append((float(m.group(2) + '.' + m.group(3)), i + 1, m.group(1)))

print('== %s: %d anchors (cal, line, proc)' % (path, len(anch)))
for a in anch:
    print('   %8.1f s  L%-6d %s' % a)

hits = [(i + 1, l) for i, l in enumerate(lines) if re.search(pat, l)]
print('\n== %d hits for /%s/ (line order, not time order) ==' % (len(hits), pat))
for ln, txt in hits:
    before = [a for a in anch if a[1] <= ln]
    after = [a for a in anch if a[1] > ln]
    lo = before[-1] if before else None
    hi = after[0] if after else None
    band = ('>=%8.1f' % lo[0]) if lo and not hi else \
           ('  ?     ') if not lo and not hi else \
           ('<=%8.1f' % hi[0]) if not lo else \
           ('%8.1f..%8.1f' % (lo[0], hi[0]))
    print('L%-6d %s  %s' % (ln, band, txt.strip()[:120]))
