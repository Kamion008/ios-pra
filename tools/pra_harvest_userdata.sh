#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Pull the PRA userdata partition (the iOS root volume) off the phone while
# TWRP is running, so the unified-log archives (private/var/db/diagnostics)
# can be read on the host.
#
#   tools/pra_harvest_userdata.sh [OUTDIR]
#
# The phone must be in TWRP (adb), not booting XNU. The iOS root is an HFS+
# volume on userdata; TWRP cannot mount it, so the raw partition is pulled
# and the host tools read it (7z reads HFS+ volumes).
#
# The pull is RESUMABLE: it dd's the partition in 64 MiB chunks and records
# the byte offset reached in OUTDIR/.offset, so a dropped adb link continues
# where it stopped instead of starting over.
set -eu

OUTDIR=${1:-/tmp/opencode/pra/userdata}
SERIAL=${PRA_SERIAL:-SERIAL}
DEV=${PRA_USERDATA_DEV:-/dev/block/mmcblk0p58}
CHUNK=${PRA_HARVEST_CHUNK_MB:-64}

mkdir -p "$OUTDIR"
IMG="$OUTDIR/userdata.img"
OFFFILE="$OUTDIR/.offset"

[ -f "$OFFFILE" ] || echo 0 > "$OFFFILE"
OFF=$(cat "$OFFFILE")
TOTAL=$(adb -s "$SERIAL" shell "blockdev --getsize64 $DEV" 2>/dev/null | tr -d '\r')
TOTAL=${TOTAL:-14684258304}
CHUNK_B=$((CHUNK * 1024 * 1024))

echo "harvest: $DEV -> $IMG, total $TOTAL B, resuming at $OFF"

while [ "$OFF" -lt "$TOTAL" ]; do
    COUNT=$(( (TOTAL - OFF + CHUNK_B - 1) / CHUNK_B ))
    SKIP=$(( OFF / CHUNK_B ))
    echo "== offset $OFF (chunk $SKIP, count $COUNT)"
    # dd with skip= in blocks of CHUNK_B; bs=1M is friendlier to adb.
    BS=$((CHUNK_B / 1048576))
    if adb -s "$SERIAL" exec-out dd if="$DEV" bs=1048576 skip=$((SKIP * BS)) count=$((COUNT * BS)) 2>/dev/null >> "$IMG"; then
        :
    else
        echo "!! adb read failed at $OFF - retrying"
        sleep 2
        continue
    fi
    NEWSZ=$(wc -c < "$IMG")
    if [ "$NEWSZ" -le "$OFF" ]; then
        echo "!! no progress at $OFF - retrying"
        sleep 2
        continue
    fi
    OFF=$NEWSZ
    echo "$OFF" > "$OFFFILE"
    echo "   now $OFF / $TOTAL"
done

echo "harvest done: $(wc -c < "$IMG") bytes -> $IMG"
sha256sum "$IMG"
