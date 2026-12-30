#!/bin/sh
# Several warps side by side (6 at a time): tools/shots.sh CUE OUTROOT mod:addr ... ; the environment of run_emu.sh applies to all.
# Contact sheet of each run: OUTROOT/<mod>_<addr>.png
cd "$(dirname "$0")/.."; CUE="$1"; ROOT_OUT="$2"; shift 2; mkdir -p "$ROOT_OUT"
SHEET="$(python3 tools/skill.py)/scripts/sheet.py"
export CUE ROOT_OUT SHEET PROBE="${PROBE:-warp}"
printf '%s\n' "$@" | xargs -P 6 -I{} sh -c 'n=$(echo {} | tr : _); rm -f "$ROOT_OUT/$n"/f*.png; WARP={} tools/run_emu.sh "$CUE" "$ROOT_OUT/$n"
python3.14 "$SHEET" "$ROOT_OUT/$n" --cols ${COLS_N:-8} --out "$ROOT_OUT/$n.png" >/dev/null'
