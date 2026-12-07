#!/usr/bin/env python3
"""Extract analysis-relevant records from a decoded tracev3 JSONL into a small file.

usage: extract-analysis.py <in.jsonl> <out.jsonl>
Keeps records whose Message/RawMessage/Process/Category/Subsystem match a
needle (case-insensitive), or whose Category is EventDelivery/TouchEvents.
Output: one compact JSON per line {t, pid, proc, cat, msg}.
"""
import json
import sys

NEEDLES = [
    "ignoring",            # backboardd touch rejections (subevent/touch event/...)
    "systemgestures",      # EventDelivery deferring rules
    "siri",                # Siri sessions, SiriHostedScene, siriinferenced...
    "digitizerenabled",    # BKSHIDUISensorMode assertions
    "bkshiduisensormode",  # sensor mode records
    "touchdetectionmode",  # sensor re-arm writes
    "digitizer:",          # routing lines (digitizer: tapToWake ...)
    "sweet",               # kernel SWEET HID / SWEET FB IOLog lines
    "pmk:",                # PRA pmk power key lines
    "selftest",            # synthetic selftest
    "didupdatemask",       # any other mask-related records
    "willupdatemask",
    "hoststate",           # 0202 host-state keys
    "wakeontap",
    "screenon",
    "frontboard",          # scene/frontboard transitions (SpringBoard focus)
    "lockbutton",          # lock button source records
    "idle timer",
    "backlight",
    "displaystate",
    "devicewake",          # NotificationDeviceWake records
]

CATS = {"EventDelivery", "TouchEvents"}


def main():
    inp, outp = sys.argv[1], sys.argv[2]
    n = kept = 0
    with open(inp) as fin, open(outp, "w") as fout:
        for line in fin:
            n += 1
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = (r.get("Message", "") or "") + " " + (r.get("RawMessage", "") or "")
            msg = msg.lower()
            proc = (r.get("Process", "") or "").lower()
            cat = r.get("Category", "") or ""
            sub = (r.get("Subsystem", "") or "").lower()
            hit = cat in CATS or any(nd in msg or nd in proc or nd in sub
                                     for nd in NEEDLES)
            if not hit:
                continue
            t = r.get("Time", "")
            # keep only the seconds.fraction part (all records are 1970-01-01T..)
            if t.startswith("1970-01-01T"):
                t = t[11:].rstrip("Z")
            out = {"t": t, "pid": r.get("PID"), "proc": r.get("Process", ""),
                   "cat": cat, "msg": r.get("Message", "")}
            fout.write(json.dumps(out, separators=(",", ":")) + "\n")
            kept += 1
    print(f"{inp}: {n} records -> {kept} kept -> {outp}", file=sys.stderr)


if __name__ == "__main__":
    main()
