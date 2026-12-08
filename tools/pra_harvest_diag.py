#!/usr/bin/env python3
"""Pull only the diagnostic trees out of the PRA userdata HFSX volume.

The userdata partition (/dev/block/mmcblk0p58, 14,684,258,304 B) is an HFSX
volume holding the iOS root.  Decoding a boot needs only three trees:

    /private/var/db/diagnostics/Persist   (tracev3 archives)
    /private/var/db/diagnostics/timesync  (boot wall-clock anchor)
    /private/var/db/uuidtext              (log strings; includes dsc/)

(~550 MB, 3.8% of the partition on the T31 volume).  Instead of dd'ing the
whole partition and re-walking it with work/extract-tree.py, this tool drives
the existing block-wise reader (work/hfsx-read.py) over adb and fetches only:

  * the volume header, the extents-overflow B-tree nodes needed to resolve the
    catalog fork, and the catalog B-tree path/leaf nodes for the three trees;
  * the data extents of every file under those trees.

Every device access is a read-only `adb exec-out dd if=/dev/block/mmcblk0p58`.
Nothing is mounted, nothing is written to the phone, and no full-partition
image is created.

SAFETY GATES (all of them refuse, with an explanation):
  * target must be a device in adb state `recovery`; a `device`-state phone
    (the operator's Pixel) is never selectable, even via --serial;
  * `ro.product.model` must be HUAWEI P8 lite 2017 and `ro.product.device`
    prague; the partition size must be exactly 14,684,258,304 B;
  * the partition must not be in the mount table (we never mount it);
  * no harvest may be active: no host pra_harvest_userdata.sh process, no
    partially-written work/harvest-*/userdata.img.  Because the T31 harvest
    directory and its .offset file linger after the pull, --harvest-complete
    re-checks completion (no process, no partial image, no mid-pull offset)
    before allowing a run; it cannot bypass those checks;
  * OUTDIR must be new and outside every work/harvest-* directory.

The block cache (OUTDIR + ".cache") is created fresh per run and deleted on
success.  A cache is only reusable via --resume, and only if the volume header
still hashes the same (same boot, same TWRP session).

Usage:
  python3 tools/pra_harvest_diag.py work/diag-2026-12-09-t32
  python3 tools/pra_harvest_diag.py OUTDIR --resume
  python3 tools/pra_harvest_diag.py OUTDIR --verify work/harvest-2026-12-08
  python3 tools/pra_harvest_diag.py OUTDIR --harvest-complete --verify REF --verify-exact

Exit codes: 0 ok, 2 refused/usage, 3 extraction or verification failure.
"""
import argparse
import glob
import hashlib
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone

VERSION = 1
REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PART_BYTES = 14684258304
DEV = '/dev/block/mmcblk0p58'
TARGETS = [
    ('/private/var/db/diagnostics/Persist', 'persist'),
    ('/private/var/db/diagnostics/timesync', 'timesync'),
    ('/private/var/db/uuidtext', 'uuidtext'),
]
EXPECT_MODEL = 'HUAWEI P8 lite 2017'
EXPECT_DEVICE = 'prague'
DEFAULT_MAX_MB = 2048
PROBE_CAP = 8 * 1024 * 1024
FILE_CHUNK = 4 * 1024 * 1024
CURRENT_SERIAL = ''


def refuse(msg):
    print('REFUSE: ' + msg, file=sys.stderr)
    raise SystemExit(2)


def utcnow():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def rel(path):
    try:
        return os.path.relpath(path, REPO)
    except ValueError:
        return path


def is_under(path, parent):
    path = os.path.realpath(path)
    parent = os.path.realpath(parent)
    return path == parent or path.startswith(parent + os.sep)


def scrub(text, serial):
    text = str(text)
    if serial:
        text = text.replace(serial, '<device>')
    return text


# ---------------------------------------------------------------- adb layer

def adb_run(serial, args, timeout=180):
    try:
        p = subprocess.run(['adb', '-s', serial] + args,
                           capture_output=True, timeout=timeout)
    except FileNotFoundError:
        raise RuntimeError('adb not found in PATH')
    except subprocess.TimeoutExpired:
        raise RuntimeError('adb command timed out')
    if p.returncode != 0:
        err = p.stderr.decode('utf-8', 'replace')[:300]
        raise RuntimeError(f'adb command failed rc={p.returncode}: {err!r}')
    return p.stdout


def adb_shell(serial, command, timeout=60):
    return adb_run(serial, ['shell', command], timeout=timeout).decode(
        'utf-8', 'replace')


def adb_dd(serial, skip_blocks, count_blocks, bs=4096, timeout=180):
    """Read count_blocks allocation blocks starting at skip_blocks.

    toybox dd appends its statistics line to stdout; the caller/short-read
    check keeps only the requested leading bytes.
    """
    return adb_run(serial, ['exec-out', 'dd', f'if={DEV}', f'bs={bs}',
                            f'skip={skip_blocks}', f'count={count_blocks}'],
                   timeout=timeout)


def list_devices():
    try:
        p = subprocess.run(['adb', 'devices'], capture_output=True, text=True,
                           timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        raise RuntimeError('cannot run adb devices')
    if p.returncode != 0:
        raise RuntimeError('adb devices failed')
    devs = {}
    for line in p.stdout.splitlines()[1:]:
        line = line.strip()
        if not line or line.startswith('*'):
            continue
        parts = line.split()
        if len(parts) >= 2:
            devs[parts[0]] = parts[1]
    return devs


def pick_serial(explicit):
    devs = list_devices()
    if explicit:
        state = devs.get(explicit)
        if state != 'recovery':
            refuse('the device given by --serial/PRA_SERIAL is not in adb '
                   'state recovery (state: %s)' % (state or 'absent'))
        return explicit
    recovery = sorted(s for s, st in devs.items() if st == 'recovery')
    if not recovery:
        refuse('no adb device in state recovery (is TWRP running?)')
    if len(recovery) > 1:
        refuse('more than one adb device in state recovery; pass --serial '
               'or set PRA_SERIAL')
    return recovery[0]


def device_gates(serial):
    if list_devices().get(serial) != 'recovery':
        refuse('device left recovery state before the run')
    raw = adb_shell(
        serial,
        'getprop ro.product.model; echo @@@; '
        'getprop ro.product.device; echo @@@; '
        'getprop ro.twrp.version; echo @@@; '
        'cat /twrp_version 2>/dev/null || true; echo @@@; '
        f'blockdev --getsize64 {DEV}; echo @@@; mount')
    parts = [p.strip() for p in raw.split('@@@')]
    if len(parts) < 6:
        refuse('unexpected probe output from the device')
    model, device, twrp_prop, twrp_file, size_s, mounts = parts[:6]
    twrp = twrp_prop or twrp_file
    if model != EXPECT_MODEL or device != EXPECT_DEVICE:
        refuse(f'device identity mismatch (model={model!r} '
               f'device={device!r}); expected {EXPECT_MODEL!r}/'
               f'{EXPECT_DEVICE!r}')
    try:
        size = int(size_s.split()[0])
    except (ValueError, IndexError):
        refuse('cannot read the size of %s' % DEV)
    if size != PART_BYTES:
        refuse(f'{DEV} is {size} B, expected {PART_BYTES} B')
    if DEV in mounts or '/userdata ' in mounts:
        refuse('the userdata partition appears to be mounted; refusing to '
               'read a live filesystem')
    return {'model': model, 'device': device, 'twrp': twrp,
            'partition_bytes': size}


def fresh_volume_id(serial):
    """Read the 8 KiB volume header and hash it with the partition size."""
    raw = adb_dd(serial, 0, 2)
    if len(raw) < 8192:
        raise RuntimeError(f'short volume-header read: {len(raw)} < 8192')
    head = raw[:8192]
    sig = struct.unpack_from('>H', head, 1024)[0]
    if sig not in (0x4858, 0x482B):
        refuse(f'bad HFS signature {sig:#06x} at byte 1024')
    return hashlib.sha256(head + struct.pack('>Q', PART_BYTES)).hexdigest()


# ------------------------------------------------------------- reader layer

def load_reader(serial, cache_dir, cap_bytes):
    """Load work/hfsx-read.py and swap in a counting, bounded Device."""
    path = os.path.join(REPO, 'work', 'hfsx-read.py')
    if not os.path.exists(path):
        refuse('work/hfsx-read.py is missing — it is the proven block reader '
               'this tool drives (see work/userland-logs-2026-11-22.md §3); '
               'extract-tree.py has the same local dependency on '
               'work/hfsx-image.py')
    spec = importlib.util.spec_from_file_location('pra_hfsx_read', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.SERIAL = serial
    mod.CACHE_DIR = cache_dir
    base = mod.Device

    class LocalSubprocess:
        """Give the reader's dd calls a timeout (it has none of its own)."""
        @staticmethod
        def run(cmd, **kw):
            kw.setdefault('timeout', 180)
            return subprocess.run(cmd, **kw)

    mod.subprocess = LocalSubprocess

    class CountingDevice(base):
        cap = cap_bytes
        bytes_read = 0
        calls = 0

        def blocks(self, start, n):
            if n <= 0:
                return b''
            cls = type(self)
            if start < 0 or (start + n) * self.bs > PART_BYTES:
                raise RuntimeError(
                    f'out-of-range block read {start}+{n} at bs={self.bs}')
            if not self._has(start, n):
                need = n * self.bs
                if cls.cap and cls.bytes_read + need > cls.cap:
                    raise RuntimeError(
                        f'device read cap {cls.cap} B would be exceeded '
                        f'({cls.bytes_read} + {need})')
                cls.bytes_read += need
            last = None
            for attempt in range(3):
                try:
                    cls.calls += 1
                    return super().blocks(start, n)
                except Exception as exc:  # retry short/failed adb reads
                    last = exc
                    if attempt < 2:
                        time.sleep(2)
            raise last

    mod.Device = CountingDevice
    return mod, CountingDevice


def be(fmt, data, off):
    return struct.unpack_from('>' + fmt, data, off)


def iter_children(vol, cnid, max_leaves=256):
    """Yield (name, rtype, cnid, size, mtime, record) for folder cnid's children.

    Unlike Volume.listdir (which walks every catalog leaf from the first leaf,
    i.e. the whole 161 MB catalog B-tree), this descends to the parent ID and
    scans forward only over that directory's contiguous catalog records.
    """
    cat = vol.catalog
    target = (cnid, ())
    node = cat.root
    for _ in range(cat.depth + 2):
        nd = cat.node(node)
        kind, nrec, offs = cat.records(nd)
        if kind == -1:
            break
        if kind != 0:
            raise RuntimeError(f'unexpected catalog node kind {kind}')
        child = None
        for i in range(nrec):
            key, _ = cat.key_at(nd, offs[i])
            if key <= target:
                child = be('I', nd, offs[i + 1] - 4)[0]
            else:
                break
        if child is None:
            if nrec == 0:
                return
            child = be('I', nd, offs[1] - 4)[0]
        node = child
    else:
        raise RuntimeError('catalog descent did not reach a leaf')

    leaves = 0
    while node is not None:
        if leaves >= max_leaves:
            raise RuntimeError(
                f'catalog scan for cnid {cnid} exceeded {max_leaves} leaves')
        nd = cat.node(node)
        kind, nrec, offs = cat.records(nd)
        if kind != -1:
            raise RuntimeError(f'expected a leaf, got node kind {kind}')
        for i in range(nrec):
            key, data_off = cat.key_at(nd, offs[i])
            if key[0] < cnid:
                continue
            if key[0] > cnid:
                return
            rec = nd[data_off:offs[i + 1]]
            rtype = be('h', rec, 0)[0]
            if rtype not in (1, 2):
                continue
            name = ''.join(chr(c) for c in key[1])
            fid = be('I', rec, 8)[0]
            size = be('Q', rec, 88)[0] if rtype == 2 else 0
            mtime = be('I', rec, 16)[0]
            yield name, rtype, fid, size, mtime, rec
        nxt = be('i', nd, 0)[0]
        node = nxt if nxt > 0 else None
        leaves += 1


def safe_name(name):
    if not name or name in ('.', '..') or '/' in name or '\x00' in name:
        raise RuntimeError(f'unsafe catalog name {name!r}')
    return name


def read_fork_into(vol, rec, dst):
    fork = vol.fork_of(rec)
    tmp = dst + '.part'
    written = 0
    try:
        with open(tmp, 'wb') as f:
            while written < fork.logical_size:
                want = min(FILE_CHUNK, fork.logical_size - written)
                data = fork.read(vol.dev, vol.bs, written, want)
                if len(data) != want:
                    raise RuntimeError(
                        f'short file read at {written}: {len(data)} != {want}')
                f.write(data)
                written += len(data)
        if written != fork.logical_size:
            raise RuntimeError(
                f'file size mismatch: wrote {written}, '
                f'expected {fork.logical_size}')
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return written


def extract_tree(vol, cnid, dest, relpath, stats, outdir):
    os.makedirs(dest, exist_ok=True)
    for name, rtype, fid, size, _mtime, rec in iter_children(vol, cnid):
        name = safe_name(name)
        child_rel = (relpath + '/' + name) if relpath else name
        dst = os.path.join(dest, name)
        if not is_under(dst, outdir):
            raise RuntimeError(f'path escapes OUTDIR: {child_rel}')
        if rtype == 1:
            stats['dirs'] += 1
            extract_tree(vol, fid, dst, child_rel, stats, outdir)
            continue
        last = None
        for attempt in range(3):
            try:
                n = read_fork_into(vol, rec, dst)
                break
            except Exception as exc:
                last = exc
                if attempt < 2:
                    time.sleep(2)
        else:
            raise RuntimeError(f'cannot extract {child_rel}: {last}')
        stats['files'] += 1
        stats['bytes'] += n
        if stats['files'] % 25 == 0:
            print(f'  ... {stats["files"]} files, {stats["bytes"]} B',
                  file=sys.stderr, flush=True)


def extract_all(vol, outdir):
    stats = {'files': 0, 'dirs': 0, 'bytes': 0}
    for vpath, dest in TARGETS:
        cnid, rec = vol.walk(vpath)
        if rec is None or be('h', rec, 0)[0] != 1:
            raise RuntimeError(f'MISSING or not a folder: {vpath}')
        dst = os.path.join(outdir, dest)
        os.makedirs(dst, exist_ok=True)
        print(f'extract {vpath} -> {rel(dst)}', flush=True)
        extract_tree(vol, cnid, dst, dest, stats, outdir)
    return stats


def probe(vol, outdir):
    """List the target directories without reading any file data."""
    report = {'mode': 'probe', 'at': utcnow(), 'targets': {}}
    for vpath, dest in TARGETS:
        cnid, rec = vol.walk(vpath)
        if rec is None or be('h', rec, 0)[0] != 1:
            raise RuntimeError(f'MISSING or not a folder: {vpath}')
        files = dirs = nbytes = 0
        sample = []
        for name, rtype, _fid, size, _m, _rec in iter_children(vol, cnid):
            if rtype == 1:
                dirs += 1
            else:
                files += 1
                nbytes += size
            if len(sample) < 12:
                sample.append({'name': name, 'type': 'd' if rtype == 1 else 'f',
                               'size': size})
        report['targets'][dest] = {
            'path': vpath, 'files': files, 'dirs': dirs,
            'file_bytes': nbytes, 'sample': sample}
        print(f'{dest:9s} {vpath}: files={files} dirs={dirs} '
              f'file_bytes={nbytes}', flush=True)
    path = os.path.join(outdir, 'probe.json')
    with open(path, 'w') as f:
        json.dump(report, f, indent=1, sort_keys=True)
    print(f'probe report -> {rel(path)}')
    return report


# ------------------------------------------------------------- host gates

def harvest_state():
    """Inventory the harvest dirs without touching them."""
    rows = []
    for d in sorted(glob.glob(os.path.join(REPO, 'work', 'harvest-*'))):
        if not os.path.isdir(d):
            continue
        img = os.path.join(d, 'userdata.img')
        off = os.path.join(d, '.offset')
        size = os.path.getsize(img) if os.path.exists(img) else None
        val = None
        if os.path.exists(off):
            try:
                val = int(open(off).read().strip() or '0')
            except ValueError:
                val = -1
        rows.append({'dir': d, 'image': img if size is not None else None,
                     'image_bytes': size, 'offset': val})
    return rows


def running_harvest_procs():
    try:
        p = subprocess.run(['ps', '-eo', 'pid=,args='], capture_output=True,
                           text=True, timeout=20)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []
    hits = []
    for line in p.stdout.splitlines():
        if 'pra_harvest_userdata.sh' in line:
            hits.append(line.strip())
    return hits


def harvest_gate(allow_completed, probe_mode=False):
    """Refuse while any pull is active or any partial image exists.

    In probe mode only the "dir/offset exists" refusal is relaxed (the
    operator brief sanctions a <=10 MB metadata probe); the active-process and
    partial-image checks still run.
    """
    rows = harvest_state()
    procs = running_harvest_procs()
    partial = [r for r in rows
               if r['image_bytes'] is not None
               and 0 < r['image_bytes'] < PART_BYTES]
    bad_off = [r for r in rows
               if r['offset'] not in (None, 0) and r['offset'] < PART_BYTES]
    t31 = os.path.join(REPO, 'work', 'harvest-2026-12-08-t31')
    linger = []
    if os.path.isdir(t31):
        linger.append(rel(t31) + ' exists')
    if any(r['offset'] is not None for r in rows):
        linger.append(f'{sum(1 for r in rows if r["offset"] is not None)} '
                      'harvest .offset file(s) present')

    for r in rows:
        img = r['image_bytes']
        print(f'harvest inventory: {rel(r["dir"])} '
              f'image={img if img is not None else "-"} '
              f'offset={r["offset"] if r["offset"] is not None else "-"}',
              file=sys.stderr)

    if procs:
        refuse('a host pra_harvest_userdata.sh process is running: '
               + procs[0][:160])
    if partial:
        refuse('a harvest image is partially written: '
               + ', '.join(f'{rel(r["dir"])} {r["image_bytes"]} B'
                           for r in partial))
    if bad_off:
        refuse('a harvest .offset records a mid-pull position: '
               + ', '.join(f'{rel(r["dir"])} {r["offset"]}' for r in bad_off))
    if not linger:
        return
    if probe_mode:
        print('PROBE: harvest-in-progress existence gate relaxed for a '
              'metadata-only probe (<=8 MiB)', file=sys.stderr)
        return
    if not allow_completed:
        refuse('; '.join(linger) + ' — after the pull is complete pass '
               '--harvest-complete (it re-checks: no harvest process, no '
               'partial image, no mid-pull offset)')
    print('harvest completion attested by --harvest-complete: no process, '
          'no partial image, no mid-pull offset', file=sys.stderr)


def prep_outdir(outdir, resume):
    if os.path.exists(outdir):
        if not os.path.isdir(outdir):
            refuse(f'{rel(outdir)} exists and is not a directory')
        if not resume and os.listdir(outdir):
            refuse(f'{rel(outdir)} is not empty; use a fresh directory')
        if resume and not os.path.exists(os.path.join(outdir, '.inprogress')):
            refuse(f'{rel(outdir)} has no .inprogress marker; cannot resume')
    else:
        os.makedirs(outdir)


def check_disk(outdir, need_bytes):
    parent = outdir
    while not os.path.exists(parent):
        parent = os.path.dirname(parent)
    free = shutil.disk_usage(parent).free
    if free < need_bytes:
        refuse(f'not enough free space under {rel(parent)}: {free} B free, '
               f'need {need_bytes} B')
    return free


# --------------------------------------------------------------- manifests

SKIP = {'.inprogress', 'manifest.tsv', 'harvest-diag.json', 'probe.json'}


def tree_manifest(root):
    man = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            r = os.path.relpath(p, root)
            if os.sep not in r and r in SKIP:
                continue
            st = os.stat(p)
            man[r] = (st.st_size, sha256_file(p))
    return man


def write_manifest(outdir):
    man = tree_manifest(outdir)
    path = os.path.join(outdir, 'manifest.tsv')
    with open(path, 'w') as f:
        for r in sorted(man):
            size, digest = man[r]
            f.write(f'{size}\t{digest}\t{r}\n')
    return man, path


def verify(outdir, refroot, exact):
    ok = True
    for _vpath, dest in TARGETS:
        a = os.path.join(refroot, dest)
        b = os.path.join(outdir, dest)
        if not os.path.isdir(a):
            print(f'VERIFY: reference has no {dest}/', file=sys.stderr)
            ok = False
            continue
        rm = tree_manifest(a)
        gm = tree_manifest(b)
        missing = sorted(rm.keys() - gm.keys())
        extra = sorted(gm.keys() - rm.keys())
        mism = sorted(k for k in rm.keys() & gm.keys() if rm[k] != gm[k])
        rb = sum(s for s, _ in rm.values())
        gb = sum(s for s, _ in gm.values())
        print(f'VERIFY {dest}: ref {len(rm)} files/{rb} B, '
              f'got {len(gm)} files/{gb} B, common-mismatch {len(mism)}, '
              f'missing {len(missing)}, extra {len(extra)}')
        for k in mism[:10]:
            print(f'  MISMATCH {dest}/{k}', file=sys.stderr)
        for k in missing[:10]:
            print(f'  MISSING  {dest}/{k}', file=sys.stderr)
        if mism or missing:
            ok = False
        if exact and extra:
            for k in extra[:10]:
                print(f'  EXTRA    {dest}/{k}', file=sys.stderr)
            ok = False
    return ok


# --------------------------------------------------------------------- main

def parse_args(argv):
    ap = argparse.ArgumentParser(
        description='Pull only Persist/timesync/uuidtext from the PRA HFSX '
                    'userdata partition over adb (read-only).')
    ap.add_argument('outdir', help='fresh output directory')
    ap.add_argument('--serial', default=os.environ.get('PRA_SERIAL') or None,
                    help='adb serial in recovery state (env PRA_SERIAL)')
    ap.add_argument('--resume', action='store_true',
                    help='resume into an OUTDIR with a .inprogress marker')
    ap.add_argument('--harvest-complete', action='store_true',
                    help='attest the harvest finished; re-checks no process, '
                         'no partial image, no mid-pull offset')
    ap.add_argument('--probe', action='store_true',
                    help='metadata-only listing (no file data, 8 MiB cap)')
    ap.add_argument('--max-mb', type=int, default=DEFAULT_MAX_MB,
                    help=f'hard device-read cap in MiB (default {DEFAULT_MAX_MB})')
    ap.add_argument('--cache-dir', default=None,
                    help='cache directory (default OUTDIR + ".cache")')
    ap.add_argument('--keep-cache', action='store_true',
                    help='keep the block cache after success')
    ap.add_argument('--verify', metavar='REFROOT', default=None,
                    help='verify the result against a reference tree root')
    ap.add_argument('--verify-exact', action='store_true',
                    help='with --verify: require identical file sets')
    return ap.parse_args(argv)


def main(argv):
    global CURRENT_SERIAL
    args = parse_args(argv)
    outdir = os.path.abspath(args.outdir)
    cache = os.path.abspath(args.cache_dir or outdir + '.cache')
    if not args.probe and args.max_mb <= 0:
        refuse('--max-mb must be positive')
    cap = (PROBE_CAP if args.probe else args.max_mb * 1024 * 1024)

    for d in glob.glob(os.path.join(REPO, 'work', 'harvest-*')):
        if is_under(outdir, d):
            refuse(f'OUTDIR is inside {rel(d)}; pick a fresh directory')
    harvest_gate(args.harvest_complete, probe_mode=args.probe)
    prep_outdir(outdir, args.resume)
    if os.path.exists(cache) and not args.resume:
        refuse(f'cache {rel(cache)} exists; use --resume or remove it')
    if args.resume and not os.path.isdir(cache):
        refuse(f'cache {rel(cache)} is missing; cannot resume')
    if args.probe and args.verify:
        refuse('--probe and --verify are different modes')
    if not args.probe:
        check_disk(outdir, 2 * 1024 * 1024 * 1024)

    t0 = time.time()
    serial = pick_serial(args.serial)
    CURRENT_SERIAL = serial
    info = device_gates(serial)
    head_id = fresh_volume_id(serial)

    marker = os.path.join(outdir, '.inprogress')
    if args.resume:
        try:
            old = json.load(open(marker))
        except (OSError, ValueError):
            refuse('.inprogress marker is unreadable')
        if old.get('volume_sha256') != head_id:
            refuse('the volume header changed since the interrupted run '
                   '(phone rebooted or userdata was written); the cache is '
                   'stale — delete OUTDIR and its cache and start over')
        if old.get('targets') != [list(t) for t in TARGETS]:
            refuse('target list changed since the interrupted run')
    else:
        with open(marker, 'w') as f:
            json.dump({'tool': 'pra_harvest_diag.py', 'version': VERSION,
                       'started_utc': utcnow(), 'volume_sha256': head_id,
                       'targets': [list(t) for t in TARGETS]}, f, indent=1)

    mod, dev_cls = load_reader(serial, cache, cap)
    print(f'volume id {head_id[:16]}…; cache {rel(cache)}; '
          f'cap {cap} B', file=sys.stderr)
    try:
        vol = mod.Volume()
    except SystemExit as exc:
        refuse(f'volume open failed: {exc}')

    if args.probe:
        probe(vol, outdir)
        print(f'device bytes read {dev_cls.bytes_read} B in '
              f'{dev_cls.calls} calls, {time.time() - t0:.1f} s',
              file=sys.stderr)
        if not args.keep_cache:
            shutil.rmtree(cache, ignore_errors=True)
        return 0

    stats = extract_all(vol, outdir)
    man, man_path = write_manifest(outdir)
    man_sha = sha256_file(man_path)
    elapsed = time.time() - t0
    doc = {
        'tool': 'pra_harvest_diag.py', 'version': VERSION,
        'finished_utc': utcnow(), 'elapsed_s': round(elapsed, 1),
        'device': info, 'volume_sha256': head_id,
        'targets': [{'path': p, 'out': d} for p, d in TARGETS],
        'stats': stats, 'manifest': 'manifest.tsv',
        'manifest_sha256': man_sha,
        'device_bytes_read': dev_cls.bytes_read,
        'device_read_calls': dev_cls.calls,
        'cache': rel(cache), 'cache_kept': bool(args.keep_cache),
    }
    with open(os.path.join(outdir, 'harvest-diag.json'), 'w') as f:
        json.dump(doc, f, indent=1, sort_keys=True)
    print(f'DONE {stats["files"]} files, {stats["dirs"]} dirs, '
          f'{stats["bytes"]} B in {elapsed:.1f} s; device read '
          f'{dev_cls.bytes_read} B; manifest {man_sha[:16]}…')
    os.unlink(marker)
    if not args.keep_cache:
        shutil.rmtree(cache, ignore_errors=True)

    if args.verify:
        if not verify(outdir, os.path.abspath(args.verify),
                      args.verify_exact):
            print('VERIFY FAILED', file=sys.stderr)
            return 3
        print('VERIFY OK')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:
        print('FAIL:', type(exc).__name__,
              scrub(exc, CURRENT_SERIAL or os.environ.get('PRA_SERIAL', '')),
              file=sys.stderr)
        sys.exit(3)
