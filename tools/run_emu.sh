#!/bin/sh
# Headless Mesen run of a .cue with tools/boot.lua. Usage: TM2_KEYS=... TM2_FRAMES=... tools/run_emu.sh CUE OUTDIR
# Uses the shared portable Mesen (tools/mesen). Each run gets its own .cue name (nadiatest_<OUTDIR name>), so runs can go
# side by side and the save deleted here is only ever this run's own, never a player's.
# Quick runs: start from a state saved after the 80 s Arcade Card load (TM2_LOAD=frame:file), at most 4 at once.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
[ $# -eq 2 ] || { echo "usage: run_emu.sh CUE OUTDIR" >&2; exit 2; }
CUE="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
mkdir -p "$2"
OUT="$(cd "$2" && pwd)"
NAME="nadiatest_$(basename "$OUT")"
RUNCUE="$(dirname "$CUE")/$NAME.cue"
cp "$CUE" "$RUNCUE"
SAV="$ROOT/tools/mesen/Mesen.app/Contents/MacOS/Saves/$NAME.sav"
# Backup RAM changes the boot, so start empty unless TM2_KEEP_SAV=1.
[ -n "$TM2_KEEP_SAV" ] || rm -f "$SAV"
TM2_OUT="$OUT" "$ROOT/tools/mesen/Mesen.app/Contents/MacOS/Mesen" --testRunner --timeout="${TM2_TIMEOUT:-60}" "$RUNCUE" "$ROOT/tools/boot.lua" ${PROBE:+"$ROOT/tools/lua/$PROBE.lua"} >/dev/null 2>&1 &
PID=$!
# Mesen's own timeout does not fire when the emulated machine hangs
( n=0; while [ $n -lt "${TM2_TIMEOUT:-60}" ] && kill -0 $PID 2>/dev/null; do sleep 1; n=$((n + 1)); done; kill $PID 2>/dev/null ) &
wait $PID
rc=$?
rm -f "$RUNCUE"
[ -n "$TM2_KEEP_SAV" ] || rm -f "$SAV"
exit $rc
