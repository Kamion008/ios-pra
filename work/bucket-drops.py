#!/usr/bin/env python3
"""Bucket 'ignoring subevent' drops per 10 s for a decoded tracev3 JSONL.

uptime(t) = Time(t) - (epoch + boot_offset), boot_offset = the boot's
timesync BootTime in seconds (wall clock at boot = epoch + offset).

usage: bucket-drops.py <jsonl> <boot_offset_ns> [needle]
"""
import json
import sys
from collections import Counter
from datetime import date as _date


def parse_time(s):
    # e.g. 1970-01-01T00:01:58.513045542Z -> epoch seconds as float (us precision)
    s = s.rstrip("Z")
    date, tm = s.split("T")
    y, mo, d = (int(x) for x in date.split("-"))
    if "." in tm:
        hms, frac = tm.split(".")
    else:
        hms, frac = tm, "0"
    h, mi, sec = (int(x) for x in hms.split(":"))
    frac = (frac + "000000")[:6]
    days = _date(y, mo, d).toordinal() - _date(1970, 1, 1).toordinal()
    return days * 86400 + h * 3600 + mi * 60 + sec + int(frac) / 1e6


def main():
    path = sys.argv[1]
    off = int(sys.argv[2]) / 1e9 if len(sys.argv) > 2 else 0.0
    needle = (sys.argv[3] if len(sys.argv) > 3 else "ignoring subevent").lower()
    drops = []
    tmin = tmax = None
    n = 0
    with open(path) as f:
        for line in f:
            n += 1
            r = json.loads(line)
            t = parse_time(r["Time"])
            if tmin is None or t < tmin:
                tmin = t
            if tmax is None or t > tmax:
                tmax = t
            if needle in (r.get("Message", "") + " " + r.get("RawMessage", "")).lower():
                drops.append(t)
    print(f"records={n} drops={len(drops)} boot_offset={off:.6f}s")
    print(f"uptime span: {tmin - off:.3f} .. {tmax - off:.3f} s")
    buckets = Counter(int((t - off) // 10) * 10 for t in drops)
    print("drops per 10 s bucket:")
    for b in sorted(buckets):
        print(f"  {b}: {buckets[b]}")
    if drops:
        ds = sorted(drops)
        print(f"first drop uptime: {ds[0] - off:.3f} s   last: {ds[-1] - off:.3f} s")
        wins = []
        start = prev = ds[0]
        for t in ds[1:]:
            if t - prev > 30:
                wins.append((start, prev))
                start = t
            prev = t
        wins.append((start, prev))
        print(f"windows (gap>30s splits): {len(wins)}")
        for a, b in wins:
            cnt = sum(1 for t in ds if a <= t <= b)
            print(f"  {a - off:.2f} .. {b - off:.2f} s : {cnt} drops")


if __name__ == "__main__":
    main()
