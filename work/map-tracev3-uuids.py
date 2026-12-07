#!/usr/bin/env python3
"""Map tracev3 files -> boot UUIDs by scanning header chunks for timesync UUIDs.

For every Persist/*.tracev3 file, scan the first 8 KiB for the raw 16-byte
form of each boot UUID parsed from the timesync file. Report the mapping and
the offset where the UUID was found (sanity: it must sit in the header chunk).
"""
import glob
import os
import struct
import sys

# timesync walk inline (same format as parse-timesync.py)
def timesync_boots(path):
    data = open(path, "rb").read()
    off = 0
    boots = []
    while off + 4 <= len(data):
        sig, hsize = struct.unpack_from("<HH", data, off)
        if sig != 0xbbb0:
            break
        uuid = data[off + 8:off + 24].hex()
        num, den = struct.unpack_from("<II", data, off + 24)
        boottime, = struct.unpack_from("<q", data, off + 32)
        boots.append({"off": off, "uuid": uuid, "num": num, "den": den,
                      "boottime_ns": boottime})
        off += 48
        while off + 4 <= len(data):
            (rsig,) = struct.unpack_from("<I", data, off)
            if rsig != 0x207354:
                break
            off += 32
    return boots


def main():
    ts = sys.argv[1]
    persist_dir = sys.argv[2]
    boots = timesync_boots(ts)
    by_uuid = {b["uuid"]: i for i, b in enumerate(boots)}
    print(f"timesync: {len(boots)} boots")

    files = sorted(glob.glob(os.path.join(persist_dir, "*.tracev3")))
    print(f"{len(files)} tracev3 files")
    for f in files:
        data = open(f, "rb").read(8192)
        hits = []
        for u in by_uuid:
            ub = bytes.fromhex(u)
            start = 0
            while True:
                i = data.find(ub, start)
                if i < 0:
                    break
                hits.append((u, i))
                start = i + 1
        name = os.path.basename(f)
        if not hits:
            print(f"{name} ({os.path.getsize(f)} B): NO UUID HIT in first 8 KiB")
        for u, i in hits:
            idx = by_uuid[u]
            print(f"{name} ({os.path.getsize(f)} B): boot#{idx+1} uuid={u} @file+0x{i:x}")


if __name__ == "__main__":
    main()
