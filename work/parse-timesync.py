#!/usr/bin/env python3
"""Parse an Apple .timesync file into boot records.

Format (from go-macos-unifiedlogs timesync.go):
  TimesyncBoot: u16 sig 0xbbb0 | u16 header_size | u32 unknown |
                u128be BootUUID (16 B, raw order) | u32 timebase_num |
                u32 timebase_den | i64 BootTime (ns since UNIX epoch) |
                u32 timezone_offset_mins | u32 daylight_savings
  Timesync record (follows until next 0xbbb0): u32 sig 0x207354 | u32 flags |
                u64 KernelTime (mach continuous) | i64 Walltime (ns epoch) |
                u32 timezone | u32 daylight_savings
"""
import struct
import sys
from datetime import datetime, timezone


def parse(path):
    data = open(path, "rb").read()
    off = 0
    boots = []
    while off + 4 <= len(data):
        sig, hsize = struct.unpack_from("<HH", data, off)
        if sig != 0xbbb0:
            print(f"@0x{off:x}: unexpected sig 0x{sig:x}, stopping")
            break
        (unknown,) = struct.unpack_from("<I", data, off + 4)
        uuid = data[off + 8:off + 24]
        num, den = struct.unpack_from("<II", data, off + 24)
        boottime, = struct.unpack_from("<q", data, off + 32)
        tzoff, dst = struct.unpack_from("<II", data, off + 40)
        rec = {
            "off": off,
            "hsize": hsize,
            "unknown": unknown,
            "uuid": uuid.hex(),
            "num": num,
            "den": den,
            "boottime_ns": boottime,
            "tzoff_mins": tzoff,
            "dst": dst,
            "syncs": [],
        }
        boots.append(rec)
        off += 48  # header is 48 B (0xbbb0..dst); sync records follow
        # consume Timesync records until next 0xbbb0 or EOF
        while off + 4 <= len(data):
            (rsig,) = struct.unpack_from("<I", data, off)
            if rsig == 0x207354:
                flags, ktime, wtime, rtz, rdst = struct.unpack_from("<IIqII", data, off + 4)
                rec["syncs"].append({
                    "flags": flags,
                    "kernel_time": ktime,
                    "walltime_ns": wtime,
                    "tz": rtz,
                    "dst": rdst,
                })
                off += 32
            else:
                break
    return boots


def fmt_ns(ns):
    try:
        return datetime.fromtimestamp(ns / 1e9, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    except (OverflowError, OSError, ValueError):
        return "<out of range>"


def main():
    path = sys.argv[1]
    boots = parse(path)
    print(f"{path}: {len(boots)} boot records, file {len(open(path,'rb').read())} B")
    for b in boots:
        bt = b["boottime_ns"]
        syncs = b["syncs"]
        first_uptime = ""
        if syncs:
            # uptime of the first sync record relative to BootTime, in the boot's timebase
            dt = syncs[0]["kernel_time"]
            # kernel_time is mach ticks; convert with num/den if plausible
            scaled = dt * b["num"] / b["den"] if b["den"] else 0
            first_uptime = f"first sync kernel={dt} (x{b['num']}/{b['den']}={scaled/1e9:.3f}s) wall={fmt_ns(syncs[0]['walltime_ns'])}"
        print(f"@0x{b['off']:05x} uuid={b['uuid']} tb={b['num']}/{b['den']} "
              f"boottime={bt} ns = {bt/1e9:.6f} s = {fmt_ns(bt)} tz={b['tzoff_mins']}min "
              f"syncs={len(syncs)} {first_uptime}")


if __name__ == "__main__":
    main()
