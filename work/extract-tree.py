#!/usr/bin/env python3
"""Recursively extract a directory tree from the userdata image.

  HFSX_IMAGE=work/harvest-2026-11-30/userdata.img \
      python3 work/extract-tree.py /private/var/db/uuidtext OUTDIR

Read-only on the image. Mirrors the directory structure under OUTDIR.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_image_module():
    path = os.path.join(HERE, 'hfsx-image.py')
    spec = importlib.util.spec_from_file_location('hfsx_image', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def extract_dir(mod, vol, cnid, rel, destdir, stats):
    for name, rtype, fid, size, mtime in vol.listdir(cnid):
        got = vol.lookup(cnid, name)
        if got is None:
            print(f'MISSING {os.path.join(rel, name)}', file=sys.stderr)
            continue
        _, frec = got
        child_cnid = mod.be('I', frec, 8)[0]
        if rtype == 1:  # directory
            sub_rel = os.path.join(rel, name) if rel else name
            sub_dst = os.path.join(destdir, name)
            os.makedirs(sub_dst, exist_ok=True)
            extract_dir(mod, vol, child_cnid, sub_rel, sub_dst, stats)
        elif rtype == 2:  # file
            fork = vol.fork_of(frec)
            data = fork.read(vol.dev, vol.bs, 0, fork.logical_size)
            dest = os.path.join(destdir, name)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, 'wb') as f:
                f.write(data)
            stats[0] += 1
            stats[1] += len(data)
            if stats[0] % 50 == 0:
                print(f'  ... {stats[0]} files, {stats[1]} B', file=sys.stderr)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    src = sys.argv[1].rstrip('/')
    outdir = os.path.abspath(sys.argv[2])
    mod = load_image_module()
    reader = mod.load_reader()
    vol = reader.Volume()
    cnid, rec = vol.walk(src)
    if rec is None:
        raise SystemExit(f'MISSING {src}')
    rtype = reader.be('h', rec, 0)[0]
    if rtype != 1:
        raise SystemExit(f'{src} is not a directory')
    stats = [0, 0]
    os.makedirs(outdir, exist_ok=True)
    extract_dir(reader, vol, cnid, '', outdir, stats)
    print(f'extracted {stats[0]} files, {stats[1]} B -> {outdir}')


if __name__ == '__main__':
    main()
