# harvest-diag design — pull only Persist / timesync / uuidtext over adb

Status: tool written and validated against the completed T31 full image on
disk.  The live over-adb run has NOT been executed: the PRA left adb right
after the T31 harvest completed (12:30 UTC), so the only device storage read
made here is the 1 MiB superblock probe described in §3.  §8 (TEST-HOWTO) is mandatory
before the tool is trusted for a boot cycle.

All claims are labelled **FACT** (observed, command/output quoted),
**INFERENCE** (reasoned from facts, not directly observed) or **UNKNOWN**.
Arithmetic is from `python3 -c`/`bc`, quoted beside the result.

---

## 0. TL;DR

- **Chosen: approach B** — drive the existing HFSX block reader
  (`work/hfsx-read.py`) over adb, but fetch only the volume metadata, the
  catalog B-tree path/leaf nodes for the three trees, and those files' data
  extents.  A new targeted catalog walk (`iter_children`) replaces the
  reader's `listdir`, which walks the whole 161 MB catalog for every
  directory.
- **Measured on the T31 image (FACT, image stand-in for the device):**
  569,843,712 B of device reads produce 560,165,098 B of payload, versus
  14,684,258,304 B for the full partition pull.
  `python3 -c 'print(round(14684258304/569843712,2))'` → **25.77×** less.
- **Exactness (FACT):** the tool's output from the T31 image is byte-identical
  to `work/extract-tree.py`'s output from the same image: `diff -r` empty,
  521 files / 560,165,098 B, and both manifest files have the same SHA-256
  `30a1c39f…`.
- **Refuted:** A (kernel HFS mount — TWRP 3.5.2 has no `hfsplus`/`hfs` in
  `/proc/filesystems`; the recorded 2026-11-22 mount returns ENODEV) and C (no
  userspace HFS tools in TWRP's bin dirs).
- **Safety:** read-only `adb exec-out dd` only; never mounts; refuses any
  non-`recovery` device (the Pixel is in `device` state and is refused even if
  named explicitly), refuses while a harvest is active or partial, bounds every
  read to the partition, and uses a per-run cache keyed to the volume header.
- **Remaining unknown:** the full ~2,800-call adb run's wall time and link
  stability; the 2026-11-22 session already pulled file data through the same
  reader (~60 MB, recorded), but this tool's 543 MiB scale-up is untested on
  the wire.

---

## 1. The problem, in measured numbers

The decode needs exactly three trees (FACT, `work/logparse/README.md` and the
T30 decode notes):

```
/private/var/db/diagnostics/Persist   tracev3 unified-log archives
/private/var/db/diagnostics/timesync  one append-only timesync file (+ .migrated)
/private/var/db/uuidtext              shared strings; includes dsc/
```

T31 payload measured by the tool from the completed image (FACT,
`work/diag-poc/image-check.json`):

```
files=521 dirs=211 bytes=560165098
```

Arithmetic (quoted script output):

```
python3 -c "P=14684258304; pay=560165098; print(round(pay/P*100,3))"
3.815
```

So 3.815% of the partition carries everything the decoder needs.  The old
pipeline pulls 100% and then runs `extract-tree.py` against the image once per
tree.  Each `listdir` call walks the whole 161 MB catalog; for `uuidtext` that
is 212 walks (one for the root plus one per subdirectory), i.e.
34,233,909,248 B of logical catalog reads (script output `uuid_walk_bytes_GiB
31.88`).  The tool never creates `userdata.img`.

The three trees' current reference counts (T30) versus the T31 extraction
(FACT, `work/diag-poc/reference-compare.json`):

| tree | T30 ref (files/B) | T31 tool (files/B) | result |
|---|---|---|---|
| persist | 68 / 397,478,240 | 70 / 409,208,728 | all 68 old files SHA-match; +2 new tracev3 (0x45, 0x46) |
| timesync | 2 / 5,296 | 2 / 5,408 | old 5,296 B is a byte-prefix; +112 B appended by the T31 boot |
| uuidtext | 449 / 150,950,962 | 449 / 150,950,962 | all 449 files SHA-match, no extras |

---

## 2. Device probes (approach A and C evidence)

Commands (run with the recovery serial from `adb devices` at runtime; the
serial is never stored):

```sh
SER=$(adb devices | awk '$2=="recovery"{print $1}')
adb -s "$SER" shell 'cat /proc/filesystems'
adb -s "$SER" shell 'mount'
adb -s "$SER" shell 'getprop ro.product.model; getprop ro.product.device; \
  getprop ro.build.version.release; getprop ro.twrp.version'
adb -s "$SER" shell 'ls /sbin /system/bin /vendor/bin /usr/bin | \
  grep -i -E "hfs|hfsplus|hfsx|mkfs|fsck"'
adb -s "$SER" shell 'busybox'
adb -s "$SER" shell 'blockdev --getsize64 /dev/block/mmcblk0p58'
```

Observed (FACT, 2026-12-08):

- `/proc/filesystems` lists `ext3 ext2 ext4 squashfs vfat msdos exfat
  ecryptfs sdcardfs cifs fuseblk fuse fusectl overlay f2fs` plus nodev
  pseudo-filesystems.  **No `hfs`, no `hfsplus`.**  (`grep -i hfs` matches only
  `squashfs`; the 2026-11-22 record in `work/userland-logs-2026-11-22.md` §2
  shows the same.)
- `mount` shows rootfs/tmpfs/devpts/proc/sysfs/cgroup/`/cache` (ext4); **no
  userdata or mmcblk0p58 mount**.
- Model `HUAWEI P8 lite 2017`, device `prague`, Android `9`, TWRP
  `3.5.2_9-0`; `blockdev --getsize64` = **14,684,258,304**.
- bin-dir grep: only `e2fsck fsck.exfat fsck.f2fs fsck.fat fsck.ntfs
  mkfs.f2fs mkfs.fat mkfs.ntfs` — no HFS tool.  `busybox` prints nothing
  (TWRP is toybox-only).

Historical mount test (FACT as recorded in `work/userland-logs-2026-11-22.md`
§2; not re-run today because the PRA was not on adb after 12:30 UTC, and the
current `/proc/filesystems` agrees):

```
mount -t hfsplus -o ro /dev/block/mmcblk0p58 /tmp/iosro
  -> mount: '/dev/block/mmcblk0p58'->'/tmp/iosro': No such device   (rc=1)
mount -t hfs -o ro /dev/block/mmcblk0p58 /tmp/iosro
  -> mount: '/dev/block/mmcblk0p58'->'/tmp/iosro': No such device   (rc=1)
```

`ENODEV` means the filesystem type is not registered, not busy.  There is no
HFS module directory to load from.

**Conclusion: approach A is refuted on this TWRP build (FACT).**  The support
check stays as step 1 of the TEST-HOWTO because a future TWRP could add the
driver; a read-only mount would then need a separate explicit approval, since
any HFS mount can trigger journal replay (a write).

Approach C is refuted by the same bin-dir evidence (FACT).  Even if an
`hfsplus` userspace tool existed, it would still need to read the raw
partition, so B would remain the fallback.

---

## 3. Volume layout (from the 1 MiB device probe and the T31 image)

The live probe (FACT): one allowed small read during the harvest,

```sh
adb -s "$SER" exec-out dd if=/dev/block/mmcblk0p58 bs=4096 count=256 \
  > work/diag-poc/head1m.raw
```

1,048,576 B in 0.091 s (11.0 MiB/s, measured while the full pull was running;
the rate is therefore a lower bound).  Truncated to exactly 1 MiB; SHA-256
`c7c71e93c95f5758ad1cd585f14c1a1f9ca087cba4249fdb3dddc7d5e562a94b`.

Parse (`work/diag-poc/poc_parse.py`, quoted output):

```
volume header @1024: sig=0x4858 version=5 attributes=0x80002000
lastMounted=HFSJ journalInfoBlock=0x6f
fileCount=182927 folderCount=135852 blockSize=4096 totalBlocks=3585024 freeBlocks=969088
blockSize*totalBlocks=14684258304 partition=14684258304 match=True
allocation logical=450560   totalBlocks=110   extents=1 [(1, 110)]
extents    logical=5242880  totalBlocks=1280  extents=1 [(2160, 1280)]
catalog    logical=161480704 totalBlocks=39424 extents=8
           [(34416,2816),(103903,2816),(130404,2816),(156949,2816),
            (174880,2816),(191845,2816),(209711,2816),(290353,2816)]
  NOTE: inline extents cover 22528 of 39424 blocks (overflow B-tree needed)
attributes logical=11534336 totalBlocks=2816 extents=1 [(3440, 2816)]
catalog first extent start block=34416 byte offset=140967936 in-head=False
```

FACT: the 1 MiB head read from the **live device** is byte-identical to the
first 1 MiB of the completed T31 image:

```sh
cmp -n 1048576 work/diag-poc/head1m.raw work/harvest-2026-12-08-t31/userdata.img
  -> no output (identical)
```

The image is 14,684,258,410 B (106 B past the 14,684,258,304 B partition end,
the known toybox-stats tail; FACT, `wc -c`).  The catalog B-tree header read
from the image (FACT, `image-check.json`): node size 8,192 B, depth 3,
`catalog_bytes=161,480,704` → 19,712 nodes
(`python3 -c 'print(161480704//8192)'` → 19712).

The catalog fork needs its overflow extents (8 inline extents cover 22,528 of
39,424 blocks), so the reader resolves 6 records from the extents-overflow
B-tree; the volume header gives that B-tree's first extent at block 2160.
This is exactly what `hfsx-read.py` already does.

---

## 4. Chosen approach B — design

### 4.1 What the tool does

`tools/pra_harvest_diag.py` (new, stdlib only, imports `work/hfsx-read.py` by
path without modifying it; that reader is a local, untracked work artifact —
the same dependency pattern as the tracked `work/extract-tree.py` importing
untracked `work/hfsx-image.py` — and the tool refuses with an explanation if it
is missing):

1. **Gates** (§6) — device identity, state, mount table, harvest inactivity,
   OUTDIR/cache/disk checks.
2. **Volume ID** — read 8 KiB from block 0 (`exec-out dd bs=4096 count=2`),
   verify the HFS/HFSX signature at byte 1024, hash it with the partition size.
   This is the resume key; a mismatched hash means the boot/volume changed.
3. **Reader** — load `work/hfsx-read.py`; replace its `Device` with a subclass
   that (a) refuses any block range outside 14,684,258,304 B, (b) enforces a
   2 GiB default read cap, (c) retries failed reads 3×, (d) gives the reader's
   `subprocess.run` a 180 s timeout (the stock reader has none).
4. **Metadata** — `Volume()` reads the volume header, the extents-overflow
   B-tree nodes and the catalog fork; `iter_children(cnid)` descends the
   catalog B-tree to the directory's parent ID and scans forward only over
   that directory's contiguous leaf records.  The stock `listdir` instead
   walks every leaf from `firstLeaf`; for `uuidtext`'s tree (212 `listdir`
   calls: the root plus 211 subdirectories) that is
   212 × 19,712 = 4,178,944 node reads = 34,233,909,248 B of logical catalog
   (`python3 -c` output: `uuid_walk_nodes 4178944`, `uuid_walk_bytes_GiB 31.88`).
   Measured effect: `extract-tree.py` on `uuidtext` took **267 s** locally;
   the tool's whole extraction (all three trees) took **1.2 s** locally.
5. **Data** — for every file, resolve its fork extents (inline + overflow) and
   read the file in 4 MiB chunks through the same on-demand `Device`.  Each
   adb call fetches ≤ 512 blocks (2 MiB) of a contiguous extent run, exactly
   as the proven `hfsx-read.py` reader does.  Files are written `<name>.part`
   then renamed, so an interrupted run never leaves a truncated file.
6. **Manifest** — `manifest.tsv` (`size<TAB>sha256<TAB>relpath`) plus
   `harvest-diag.json` (device model/TWRP/size, stats, read counts, manifest
   hash; **no serial**).  Optional `--verify REF --verify-exact` compares the
   three subtrees against a reference extraction.

Output layout matches the existing harvest dirs exactly:
`OUTDIR/persist/…`, `OUTDIR/timesync/…`, `OUTDIR/uuidtext/…` (lowercase
names, contents flattened one level, same as `extract-tree.py`).

### 4.2 Measured cost (T31 image as the block source)

An instrumented `ImageDevice` (same `blocks()` calls the adb `Device` makes)
counted (FACT, `work/diag-poc/count_reads.py` output):

```
volume init:            24,576 B, 5 reads
metadata-only walk:     7,544,832 B, 921 reads   (whole tree, no file data)
full extraction:       569,843,712 B, 2771 reads, est. 2819 adb calls
payload:               560,165,098 B
overhead:              9,678,614 B (1.728% of payload)
```

`python3 -c` ratios: `dev_MiB 543.45`, `full_dev_ratio 25.77`,
`read_pct 3.881`.  Peak host disk during a run = output + cache =
`peak_GiB 1.052` (the cache is deleted on success), versus the old flow's
`old_GiB 14.2` (`python3 -c` output), a 13.49× peak-space reduction.

The 11.0 MiB/s probe implies ~50 s of pure transfer under harvest contention (`payload_transfer_s_at_11MiBps 49.5`); the ~2,819 adb spawns add
overhead.  **INFERENCE:** a full run should be a few minutes, not the
~12-minute full pull, but the live figure is UNKNOWN until the TEST-HOWTO
runs.

### 4.3 Why not a stitched partial image?

A "phase 1 pull metadata ranges into a file, phase 2 run `extract-tree.py` on
the stitched image" tool is feasible (the reader only needs a seekable block
source), but it duplicates the 570 MB into a second artifact, needs a hole map
and a second tool, and still cannot use `listdir` cheaply.  The reader's
`Device` + sparse bitmap cache already **is** that stitched image, created on
demand.  Rejected on complexity (INFERENCE), not infeasibility.

### 4.4 Why not just wrap `extract-tree.py` with an adb image device?

Because `extract-tree.py` calls `Volume.listdir` for every directory, which
walks the entire 161 MB catalog each time.  Measured: 267 s locally for
`uuidtext` alone (212 full walks), versus 1.2 s for the tool's targeted walk
(FACT, §4.1).  Over adb the difference would be thousands of extra 8 KiB
reads.  The targeted enumerator is the essential new code.

---

## 5. Correctness validation (host, zero device I/O)

The completed T31 image (`work/harvest-2026-12-08-t31/userdata.img`, read-only;
14,684,258,410 B, sha256
`857bcbd47a9877870f70f6db5da4a0792c53a97c21f6795f7249aec330760f06`) was used as
the block source; the same `Volume`/`Fork`/`Device` code paths run.

1. **Enumeration equivalence (FACT):** for all three parents,
   `iter_children` == `Volume.listdir` as sets of (name, type, cnid, size):
   `persist 70`, `timesync 2`, `uuidtext 212`; `identical: true` for all
   (`work/diag-poc/image-check.json`).
2. **Byte-identical extraction (FACT):** the tool extracted into
   `work/diag-poc/image-extract`; `extract-tree.py` extracted the same three
   paths from the same image into `work/diag-poc/ref-extract`:
   `diff -r work/diag-poc/image-extract work/diag-poc/ref-extract` → **empty**.
   Manifests: both 521 files / 560,165,098 B and the same SHA-256:
   `30a1c39fe87cf35364f677ac81e269569dcdafb0d25b18af00ad5df0832d517f`
   (`sha256sum work/diag-poc/{tool,ref}-manifest.tsv`).
3. **Against the T30 reference (FACT):** all 449 `uuidtext` files SHA-match
   and all 68 old `persist` files SHA-match; the 2 new tracev3 and the +112 B
   `timesync` are the T31 boot's writes.  The `timesync` old file is a
   byte-prefix of the new one (`prefix_match True`, `appended_bytes 112`).
4. **Live-vs-image head (FACT):** the 1 MiB device probe equals the image
   prefix (§3).
5. **Gate behaviour (FACT):** without `--harvest-complete` the tool refuses
   while `work/harvest-2026-12-08-t31` and any `.offset` exist (exit 2); with
   `--harvest-complete` it attests completion after re-checking no process /
   no partial image / no mid-pull offset, then refuses a phone in `device`
   state even when passed explicitly (exit 2, state only, no serial printed).

**Why the T30 reference cannot be the primary gate (FACT + INFERENCE):** the
phone booted T31 after the T30 harvest.  The T31 volume contains two more
tracev3 archives and 112 more timesync bytes; `uuidtext` is unchanged.  An
exact file-set comparison against `work/harvest-2026-12-08/` would therefore
fail by design.  The primary exact gate is the same-image comparison in §8
step 2–4; the T30 tree is the secondary sanity check (all common files must
SHA-match; extra files are the newer boot's).

---

## 6. Safety analysis

Hard gates implemented in `tools/pra_harvest_diag.py` (all verified except
where noted):

| Gate | What it prevents | Code |
|---|---|---|
| `recovery` state only; explicit serial must also be in `recovery` | touching the Pixel (`device` state) or a booted phone | `pick_serial` |
| `ro.product.model`/`ro.product.device` exact match | wrong Huawei/Pixel, even if both were in recovery | `device_gates` |
| partition size == 14,684,258,304 B | wrong partition/device | `device_gates` |
| `mount` output must not contain the partition | reading a mounted (live/writable) FS; journal replay is never triggered because nothing is ever mounted | `device_gates` |
| no host `pra_harvest_userdata.sh` process; no `userdata.img` with 0 < size < partition; no `.offset` mid-pull value | concurrent full harvest | `harvest_gate` |
| `--harvest-complete` re-checks the three conditions above | a mere flag cannot bypass an active pull | `harvest_gate` |
| OUTDIR must be new/empty, outside every `work/harvest-*` | overwriting the operator's harvest dirs | `main`/`is_under` |
| every block read within the partition; 2 GiB cap; 8 MiB probe cap | corrupt metadata causing a runaway read | `CountingDevice.blocks` |
| per-run cache keyed to SHA-256 of the 8 KiB volume header (+ partition size); `--resume` refuses a changed hash | mixing blocks from two boots | `fresh_volume_id`/`.inprogress` |
| cache dir must not exist on a fresh run | stale-cache ambiguity | `main` |
| `.part` + rename; `.inprogress` marker; resume | truncated files on interruption; resumable after an adb drop | `read_fork_into`/`main` |
| serial never printed or written; reports contain model/TWRP/size only | serial-in-file rule | `harvest-diag.json`, `scrub` |

Device I/O is limited to:

```sh
adb -s "$SER" shell 'getprop …; blockdev --getsize64 …; mount'
adb -s "$SER" exec-out dd if=/dev/block/mmcblk0p58 bs=4096 skip=N count=M
```

No `of=`, no shell writes, no `mount`, no `root/unroot`, no
`kill-server/start-server`, no reboot, no flash.  The only variable in the dd
command is `skip`/`count`, derived from HFS metadata and checked against the
partition size before every call.

What could still go wrong (all handled or explicitly residual):

- **Adb link drop mid-run** — a block fetch fails and is retried 3×; a file is
  retried 3×; otherwise the tool exits non-zero with the cache and
  `.inprogress` intact; `--resume` continues after re-verifying the volume
  header.  UNKNOWN: a very flaky link could require several resumes; the tool
  never re-reads a cached block.
- **Phone boots XNU between the full pull and the tool run** — the volume
  changes; the volume-header hash catches it on `--resume`, and the TEST-HOWTO
  exact comparison is invalid.  Run the comparison before any boot.
- **Volume mounted by someone else mid-run** — the gate checks at start; a
  later mount cannot be detected per read.  TWRP does not automount userdata
  (FACT: `mount` shows none), so this is a residual operational risk.
  **UNKNOWN** if a future TWRP changes that.
- **Unusual catalog names** (lone UTF-16 surrogates) — `safe_name`/Python
  filename encoding can fail; `extract-tree.py` has the same limitation and the
  T31 volume has only ASCII names (FACT: 449/449 exact match).
- **Stock reader's lack of timeouts** — patched locally at load time (§4.1).
- **Space** — 2 GiB free checked; peak ~1.05 GiB; cache deleted on success.
  `--keep-cache` leaves ~570 MB.
- **A non-HFSX volume / wrong block size** — the signature and
  `blockSize*totalBlocks` checks fail loudly; no silent partial tree.

---

## 7. What the proof-of-concept proved

Run within the ≤10 MB / zero-write allowance (one 1 MiB device read while the
T31 harvest was running):

Proved (FACT):
- the HFSX volume header is at byte 1024 of mmcblk0p58;
- block size 4,096 × 3,585,024 blocks = the exact partition size;
- catalog/extents/attributes fork extents parsed from the live header;
- the live head equals the completed image's prefix;
- the targeted enumerator equals `listdir` on the real T31 catalog;
- the tool's extraction equals `extract-tree.py` byte-for-byte on the T31
  image (empty `diff -r`, identical manifest SHA-256);
- read and cache bounds hold; the gate behaviour above.

Not proved (UNKNOWN):
- the full 543 MiB / ~2,819-call adb run's wall time and link stability;
- the reader's large-read path on this TWRP toybox at this scale (the
  2026-11-22 session used the same reader for ~60 MB of file data — recorded
  FACT — but not 543 MiB);
- long-run cache cleanup on a nearly full host disk (checked by the gate, not
  exercised).

The live probe (`--probe`) was written but could not run: the PRA left adb at
12:30 UTC, after the harvest completed.  Its expected read cost, measured on
the image, is 24,576 B (volume init) + 499,712 B (three immediate listings) =
524,288 B, 66 reads (`python3 -c 'print(24576+499712)'` → 524288).

---

## 8. TEST-HOWTO (run after the T31 harvest, before trusting the tool)

**Ordering is critical:** the exact gate compares the tool's device read with
`extract-tree.py`'s read of the **same boot's** full image.  Do not delete
`work/harvest-2026-12-08-t31/userdata.img` until steps 1–5 pass.  Do not boot
XNU between the full pull and step 3; a boot changes the volume and invalidates
the comparison.

Paths used below are outside `work/harvest-*` so nothing writes into the
operator's harvest dir.  The tool refuses an OUTDIR inside `work/harvest-*`.

### Step 0 — preconditions

```sh
cd /home/kamion008/Ai/ios/ios-pra
SER=$(adb devices | awk '$2=="recovery"{print $1}')   # must be non-empty
ps -eo args= | grep '[p]ra_harvest_userdata.sh' || echo "no harvest process"
wc -c work/harvest-2026-12-08-t31/userdata.img        # 14684258410
sha256sum work/harvest-2026-12-08-t31/userdata.img
```

Expected: PRA in `recovery`, no harvest process, image 14,684,258,410 B
(complete; the 106 B tail is the known toybox-stats artefact) and sha256
`857bcbd47a9877870f70f6db5da4a0792c53a97c21f6795f7249aec330760f06` (measured
2026-12-08, over the whole 14,684,258,410 B including the tail).  The size and
sha identify the exact image the tool was validated against; if either differs,
this is a different volume — do not use it as the exact gate.  Pull a fresh
image (step 2) and compare against that image's own extraction.

### Step 1 — HFS support check (approach A regression check)

```sh
adb -s "$SER" shell 'grep -i hfs /proc/filesystems'
```

Expected (FACT today): only `squashfs` (substring), **no hfsplus/hfs**.  This
is a support check only: do **not** mount the partition as part of this test,
not even read-only.  A read-only mount is still a kernel filesystem operation
that can trigger HFS journal replay (a write), so it needs a separate,
explicitly approved experiment.  The prior ENODEV result is quoted in §2.

If `hfsplus` ever appears, stop and report it; if a separately approved
read-only mount ever succeeds, approach A becomes viable (a read-only mount +
targeted tar/pull would be even cheaper).  Until then, the tool is the route.

### Step 2 — freeze the reference from the full image

The reference must be extracted from the **same image whose size and sha256
were checked in step 0**.  This is also the extraction the decode needs, so it
is not extra work.  If the image is missing, pull it now with the fallback
script (§9) while the phone is still in recovery — a full pull is a new
`work/harvest-<boot>/` directory, never an overwrite of an existing one — and
record its `wc -c` and `sha256sum` before extracting:

```sh
PRA_SERIAL="$SER" bash tools/pra_harvest_userdata.sh work/harvest-<boot>
wc -c work/harvest-<boot>/userdata.img
sha256sum work/harvest-<boot>/userdata.img
```

Note the capital `P` in `Persist` (HFSX is case-sensitive; a lowercase path is
`MISSING`).

The extraction below uses the T31 image; if step 2 pulled a fresh image, set
`IMG` to that new path first.

```sh
IMG=work/harvest-2026-12-08-t31/userdata.img
mkdir -p work/diag-t31-ref
for p in Persist timesync; do
  HFSX_IMAGE=$IMG \
    python3 work/extract-tree.py /private/var/db/diagnostics/$p \
    work/diag-t31-ref/$(echo "$p" | tr 'A-Z' 'a-z')
done
HFSX_IMAGE=$IMG \
  python3 work/extract-tree.py /private/var/db/uuidtext work/diag-t31-ref/uuidtext
```

Record counts/bytes (T31: 70 / 2 / 449 files, 560,165,098 B total).
`extract-tree.py` on `uuidtext` takes ~267 s (212 full catalog walks); this is
expected and is exactly why the tool exists.

### Step 3 — run the tool

```sh
rm -rf work/diag-t31-tool work/diag-t31-tool.cache
PRA_SERIAL="$SER" python3 tools/pra_harvest_diag.py work/diag-t31-tool \
  --harvest-complete \
  --verify work/diag-t31-ref --verify-exact
echo "rc=$?"
```

Expected: inventory lines (image/offset values only), "harvest completion
attested", a volume id, extraction progress, `DONE …`, `VERIFY …` with
`missing 0` / `common-mismatch 0` / `extra 0` for all three trees, `VERIFY OK`,
`rc=0`.  `work/diag-t31-tool/harvest-diag.json` records elapsed seconds,
device bytes read and calls.  The cache is deleted on success.

If the device drops: `--resume` with the same OUTDIR (the volume-header hash
must match); do not delete the cache between attempts.

### Step 4 — independent byte-for-byte check (do not skip)

```sh
for d in persist timesync uuidtext; do
  diff -r "work/diag-t31-tool/$d" "work/diag-t31-ref/$d" || exit 1
done
echo "subtree diff empty"
```

Expected: no output from `diff`, then `subtree diff empty`.  Compare the three
subtrees only: the tool also writes `manifest.tsv` and `harvest-diag.json` at
the output root, which the reference extraction does not have.  The formal
check is the `--verify-exact` in step 3 (it ignores the tool's own metadata
files).  The host validation in §5 additionally produced identical 521-file
manifests with SHA-256 `30a1c39f…`.

### Step 5 — T30 secondary sanity check (optional, informative)

```sh
# uuidtext: every T30 file must exist and SHA-match; extras are allowed
diff -r work/harvest-2026-12-08/uuidtext work/diag-t31-tool/uuidtext || true
# persist: 68 old files must match; 0x45/0x46 are the T31 boot's new archives
# timesync: the T30 file must be a byte-prefix of the T31 file
python3 - <<'PY'
a=open('work/harvest-2026-12-08/timesync/0000000000000002.timesync','rb').read()
b=open('work/diag-t31-tool/timesync/0000000000000002.timesync','rb').read()
print('prefix', b[:len(a)]==a, 'ref', len(a), 'new', len(b))
PY
```

Measured on the image (FACT): 449/449 uuidtext SHA-match, 68/68 old persist
SHA-match, timesync prefix True (5,296 → 5,408 B).
A `diff` mismatch on `timesync` is expected after a new boot and is **not** a
tool failure; a mismatch on any `uuidtext` or old `persist` file is.

### Step 6 — decide

- Steps 3–4 pass → adopt the tool for future boot cycles; keep the full-pull
  fallback (§9) for when it refuses or the phone is not in TWRP.
- Steps 3–4 fail → do not use the tool; use §9.  Keep
  `work/diag-t31-tool/harvest-diag.json` and the failing file paths for a
  post-mortem.

### Step 7 — cleanup

After the decode inputs are safe: delete `userdata.img` (space directive),
keep `work/diag-t31-ref/` (or the tool output, whichever the decode uses), and
delete the other extraction copy plus any `.cache` left by a `--keep-cache`
run.  Never delete `work/harvest-2026-12-07/persist` without user approval
(T29's only tracev3 copy).

---

## 9. Fallback — the current full pull (unchanged)

When the tool refuses (not in recovery, active harvest, wrong device) or fails
verification, fall back to the proven procedure.  It is **one** `dd` append for
the whole partition and **not safely resumable** onto a partial image: on a
mid-pull failure, delete the partial `userdata.img` and its `.offset` first.

```sh
PRA_SERIAL="$SER" bash tools/pra_harvest_userdata.sh work/harvest-<boot>
# watch for "harvest done" + the sha256; the image ends 106 B past the
# partition (toybox stats tail) — compare with the partition size, not equality.

HFSX_IMAGE=work/harvest-<boot>/userdata.img \
  python3 work/extract-tree.py /private/var/db/diagnostics/Persist \
  work/harvest-<boot>/persist
HFSX_IMAGE=work/harvest-<boot>/userdata.img \
  python3 work/extract-tree.py /private/var/db/diagnostics/timesync \
  work/harvest-<boot>/timesync
HFSX_IMAGE=work/harvest-<boot>/userdata.img \
  python3 work/extract-tree.py /private/var/db/uuidtext \
  work/harvest-<boot>/uuidtext
```

Then assemble the logarchive per `work/logparse/README.md` and delete the raw
only after every tree is extracted.  Cost: 14,684,258,304 B of device reads and
~14.2 GiB peak host disk (image + extraction), versus the tool's 0.57 GB and
~1.05 GiB.

---

## 10. Files and evidence index

New deliverables:

- `tools/pra_harvest_diag.py` — the tool (read-only, gates, targeted catalog
  walk, manifest/verify, probe mode, resume).
- `work/harvest-diag-design.md` — this document.

PoC / evidence (untracked scratch under `work/diag-poc/`):

- `head1m.raw` — the 1 MiB live volume-header read (SHA-256 `c7c71e93…`),
  byte-identical to the T31 image prefix.
- `poc_parse.py` / output of it — the quoted volume-header parse.
- `validate_image.py`, `count_reads.py` — image-based validation/instrumentation.
- `image-check.json` — enumeration equivalence + extraction stats.
- `reference-compare.json` — T30-vs-T31 tree comparison.
- `tool-manifest.tsv`, `ref-manifest.tsv` — identical 521-file manifests,
  SHA-256 `30a1c39f…`.
- `probe_live.py` — the probe driver (did not run: PRA left adb at 12:30 UTC).

Evidence quoted from existing files (not modified):

- `work/userland-logs-2026-11-22.md` §2 — the recorded `mount -t hfsplus`
  ENODEV result and the block-reader prior art (~60 MB transferred, 35 MB
  sparse cache, no 14 GB copy).
- `work/logparse/README.md` — the logarchive layout (Persist, timesync, dsc,
  uuidtext, 2-hex symlinks).
- `work/boots.md` T29/T30/T31 — the pipeline in use and the T30 reference
  counts.
- `HANDOFF_2026-12-08.md` §1/§8 — harvest completeness and the resumability
  warning.

---

## Appendix A — arithmetic anchors (verbatim script output)

```sh
python3 -c "
P=14684258304; pay=560165098; dev=569843712
print('partition',P); print('payload',pay,'ratio_pct',round(pay/P*100,3))
print('device_read',dev,'ratio_pct',round(dev/P*100,3))
print('full_over_dev',round(P/dev,2))
print('overhead',dev-pay,'pct_of_payload',round((dev-pay)/pay*100,3))
print('catalog_bytes',161480704,'nodes_8k',161480704//8192)
print('uuid_walk_nodes',212*(161480704//8192),
      'uuid_walk_bytes_GiB',round(212*161480704/1024**3,2))
print('peak_GiB',round((pay+dev)/1024**3,3),
      'old_GiB',round((14684258410+pay)/1024**3,2),
      'old_over_new_peak',round((14684258410+pay)/(pay+dev),2))
print('meta_MiB',round(7544832/1048576,3),
      'dev_MiB',round(dev/1048576,2), 'pay_MiB',round(pay/1048576,2))
print('probe_read_cost',24576+499712)
print('timesync_growth',5296+112)
print('t30_ref_total',397478240+5296+150950962)
"
```

```
partition 14684258304
payload 560165098 ratio_pct 3.815
device_read 569843712 ratio_pct 3.881
full_over_dev 25.77
overhead 9678614 pct_of_payload 1.728
catalog_bytes 161480704 nodes_8k 19712
uuid_walk_nodes 4178944 uuid_walk_bytes_GiB 31.88
peak_GiB 1.052 old_GiB 14.2 old_over_new_peak 13.49
meta_MiB 7.195 dev_MiB 543.45 pay_MiB 534.22
probe_read_cost 524288
timesync_growth 5408
t30_ref_total 548434498
```

## Appendix B — classification of key claims

| Claim | Label | Source |
|---|---|---|
| TWRP has no HFS/HFS+ filesystem | FACT | `/proc/filesystems`, 2026-12-08; prior ENODEV record |
| TWRP has no userspace HFS tool | FACT | bin-dir grep, 2026-12-08 |
| partition = 14,684,258,304 B; block size × blocks matches | FACT | `blockdev`, `poc_parse.py` |
| T31 image = 14,684,258,410 B, sha256 `857bcbd4…760f06` | FACT | `wc -c`, `sha256sum`, 2026-12-08 |
| catalog = 161,480,704 B, 39,424 blocks, 8 inline + overflow | FACT | `poc_parse.py` |
| targeted walk == full listdir on the three parents | FACT | `image-check.json` |
| tool output == extract-tree output on the T31 image | FACT | empty `diff -r`, identical manifests |
| T31 adds 2 tracev3 + 112 B timesync; uuidtext unchanged | FACT | `reference-compare.json` |
| device reads ≈ 570 MB, 25.8× less than the full pull | FACT (image stand-in) | `count_reads.py` |
| live adb run is a few minutes and stable | INFERENCE/UNKNOWN | not run; must be measured by §8 |
| T30 reference can be an exact gate after T31 booted | REFUTED | timesync/append + 2 new archives |
| a future TWRP could support A | UNKNOWN | periodic `/proc/filesystems` check |

## Appendix C — do-not-do reminders

- Never run the tool while `work/harvest-2026-12-08-t31/` has a growing image
  or a harvest process; the gates enforce it, but do not defeat them.
- Never mount the partition, not even read-only, without explicit approval; an
  HFS mount can trigger journal recovery = a write.  During a harvest it is
  absolutely forbidden.
- Never write into `work/harvest-2026-12-08-t31/`, `work/harvest-2026-12-07/`,
  `work/harvest-2026-11-30/`.
- Never put the device serial in a file, note, script or commit.
- Never touch the Pixel (state `device`); the tool refuses it by state, model
  and partition size.
