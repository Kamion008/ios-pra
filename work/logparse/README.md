# uparse — tracev3 decoder for the PRA harvests

Decodes the Apple unified-log `.tracev3` archives harvested from userdata into
one JSON record per log line, with wall-clock timestamps (boot-anchored via
`timesync`) and full message text (via `uuidtext` + `dsc` shared strings).

## Why it exists

The stock `github.com/Velocidex/go-macos-unifiedlogs` collapses timestamps on
the iPhone10,3's 3125/6 mach timebase to ~90 s. `timebase-3125-6.patch` adds a
3125/6 scaling branch in `timesync.go::getTimestamp`.

## Build (every session — /tmp is volatile)

```sh
MODCACHE=$(go env GOMODCACHE)
SRC="$MODCACHE/github.com/\!velocidex/go-macos-unifiedlogs@v0.0.0-20261014164346-8dc42d82b713"
rm -rf /tmp/opencode/go-unifiedlogs
cp -r "$SRC" /tmp/opencode/go-unifiedlogs
chmod -R u+w /tmp/opencode/go-unifiedlogs
cd work/logparse
cp timesync.go.patched "$SRC" 2>/dev/null || true   # not present; see below
```

Apply the patch (the module cache tree is read-only):

```sh
cd /tmp/opencode/go-unifiedlogs
patch -p1 < /home/kamion008/Ai/ios/ios-pra/work/logparse/timebase-3125-6.patch
# (the patch carries a/ b/ prefixes -> -p1; an older revision of this README
#  said -p0 and failed with "can't find file to patch")
cd /home/kamion008/Ai/ios/ios-pra/work/logparse
go mod edit -replace github.com/Velocidex/go-macos-unifiedlogs=/tmp/opencode/go-unifiedlogs
GOFLAGS=-mod=mod go build -o /tmp/opencode/uparse .
```

## Use

```sh
/tmp/opencode/uparse <logarchive-dir> ['substring'] > out.jsonl 2> out.err
# matched N records goes to stderr; JSON lines to stdout
```

Logarchive layout (the two-letter dirs must ALSO exist at the archive root as
symlinks — the parser finds uuidtext that way):

```
<archive>/
  Persist/0000000000000040.tracev3 ...
  timesync/0000000000000002.timesync
  dsc/<32hex>
  uuidtext/XX/<32hex> ...
  XX -> uuidtext/XX   (symlinks, every XX)
```

Harvesting recipe (from the T27 image):

```sh
HFSX_IMAGE=work/harvest-2026-11-30/userdata.img python3 work/extract-persist.py /tmp/x/Persist
python3 work/extract-image-path.py /tmp/x/uuidtext /private/var/db/uuidtext/XX/...   # all needed UUIDs
python3 work/extract-image-path.py /tmp/x/dsc /private/var/db/uuidtext/dsc/...       # all 29
python3 work/extract-image-path.py /tmp/x/timesync /private/var/db/diagnostics/timesync/...
```

`extract-image-path.py` nests output under a parent-dir name, so a dsc source
list goes to `/tmp/x/dsc/dsc/<uuid>`; move them up one level before parsing.
See `HANDOFF_2026-11-30.md` for the drop-count and boot-UUID analysis.