#!/usr/bin/env python3
"""Merged per-boot timeline from the analysis extracts.

usage: timeline.py <boot.jsonl> <boot_offset_ns> <out.txt>

Classes: DROP TOUCH ENQ POWER DIGI TDM SG SIRI KEY SELFTEST MARK
SIRI/SG lines are compressed (one per scene transition / rule change).
"""
import json
import re
import sys


def uptime(t, off):
    try:
        hh, mm, rest = t.split(":")
        return int(hh) * 3600 + int(mm) * 60 + float(rest) - off
    except Exception:
        return None


def main():
    path, off_ns, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    off = off_ns / 1e9
    rows = []
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            up = uptime(r["t"], off)
            if up is None:
                continue
            m = r["msg"]
            pid = r["pid"]
            cls = None
            det = m
            if "ignoring subevent" in m:
                cls = "DROP"
            elif m.startswith("SWEET HID: touch "):
                cls = "TOUCH"
            elif "queue stats enq=" in m and "type=11" in m:
                cls = "ENQ"
                det = re.sub(r".*queue stats ", "", m)
            elif "powerreq" in m:
                cls = "POWER"
                det = re.sub(r".*powerreq ", "", m)
            elif "SWEET FB: display " in m:
                cls = "POWER"
                det = m.split("SWEET FB: ")[1]
            elif "power change notified" in m:
                cls = "POWER"
                det = m.split("SWEET FB: ")[1]
            elif "display-off request ignored" in m:
                cls = "POWER"
                det = m.split("SWEET FB: ")[1] if "SWEET FB: " in m else m
            elif "UISensor mode changing to" in m:
                cls = "DIGI"
                det = m
            elif "keyvalue TouchDetectionMode" in m:
                cls = "TDM"
                det = m.split("keyvalue ")[1]
            elif "systemGestures-Main" in m and "deferring rules" in m:
                cls = "SG"
                det = "deferring rules pid:%s (systemGestures-Main)" % pid
            elif "SiriHostedScene" in m and any(k in m for k in
                    ("Scene activated", "Scene invalidated", "Foreground",
                     "scene content state changed", "Input target", "input target")):
                cls = "SIRI"
                det = m[:150]
            elif "IOHIDEventSystemConnection" in m and "Siri" in m:
                cls = "SIRI"
                det = m[:150]
            elif m.startswith("SWEET HID: powerkey") or m.startswith("SWEET HID: key 0x") \
                    or "PRA pmk: power key" in m:
                cls = "KEY"
            elif "selftest" in m:
                cls = "SELFTEST"
            elif m.startswith("SWEET HID: digitizer update masks set") \
                    or "hoststate keys published" in m \
                    or "marked display-integrated" in m:
                cls = "MARK"
            if cls:
                det = " ".join(det.split())  # collapse newlines/whitespace
                rows.append((up, cls, det, pid))
    rows.sort(key=lambda x: (x[0], x[1]))
    with open(outp, "w") as f:
        for up, cls, det, pid in rows:
            f.write(f"[{up:9.3f}] {cls:8s} {det}\n")
    print(f"{path}: {len(rows)} rows -> {outp}")


if __name__ == "__main__":
    main()
