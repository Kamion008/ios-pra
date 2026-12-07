#!/usr/bin/env python3
"""Per-boot overlay: touches vs backlight-ignores vs didUpdateMask drops.

usage: overlay.py <boot.jsonl> <boot_offset_s>

For every 10 s bucket with activity, prints:
  touch transitions (kernel), 'ignoring touch event ((reason))' counts per
  reason, 'ignoring subevent' (didUpdateMask) drops, and backlight state
  transitions found in the bucket.
"""
import json
import re
import sys
from collections import Counter, defaultdict


def main():
    path, off = sys.argv[1], float(sys.argv[2])
    touch = Counter()          # bucket -> kernel touch transitions
    ign = defaultdict(Counter)  # bucket -> reason -> count
    drop = Counter()           # bucket -> didUpdateMask drops
    bl = defaultdict(list)     # bucket -> backlight lines
    for line in open(path):
        r = json.loads(line)
        try:
            hh, mm, rest = r["t"].split(":")
            u = int(hh) * 3600 + int(mm) * 60 + float(rest) - off
        except Exception:
            continue
        b = int(u // 10) * 10
        m = r["msg"]
        if m.startswith("SWEET HID: touch "):
            touch[b] += 1
        elif "ignoring subevent" in m:
            drop[b] += 1
        else:
            mm2 = re.search(r"ignoring touch event \(\((.*?)\)\)", m)
            if mm2:
                ign[b][mm2.group(1)] += 1
            elif ("did complete update to state" in m or "sleepForSource" in m
                  or "setBacklightState" in m or "ScreenWake" in m
                  or "Backlight luminance" in m):
                bl[b].append(" ".join(m.split())[:90])
    buckets = sorted(set(touch) | set(drop) | set(ign) | set(bl))
    for b in buckets:
        parts = []
        if touch[b]:
            parts.append(f"touch={touch[b]}")
        if drop[b]:
            parts.append(f"DROPMASK={drop[b]}")
        for reason, c in ign[b].most_common():
            parts.append(f"ign({reason})={c}")
        line = f"[{b:5d}] " + "  ".join(parts)
        if bl[b]:
            line += "   | " + "; ".join(bl[b][:3])
        print(line)


if __name__ == "__main__":
    main()
