#!/bin/sh
# Show pictures by id, 6 runs at a time: tools/picshots.sh CUE OUTROOT ID .. (hex). Shots in OUTROOT/<ID>/
cd "$(dirname "$0")/.."; export CUE="$1" ROOT_OUT="$2" PROBE=warp WARP=0 SCRIPTLOG=0; shift 2
printf '%s\n' "$@" | xargs -P 6 -I{} sh -c 'PIC={} tools/run_emu.sh "$CUE" "$ROOT_OUT/{}"'
