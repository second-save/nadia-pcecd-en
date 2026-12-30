# Nadia: The Secret of Blue Water (PC Engine Super CD-ROM²): English translation

Fresh translation from the Japanese. Start every session with `docs/status.md`. User rulings: `docs/decisions.md`. Names: `glossary.md`.

## Commands
- Build (needs Pillow: python3.14 here; wla-dx): `python3.14 -X utf8 tools/build.py` -> `build/en/nadia_en.cue` (`--marker`: every page shows its id)
- Check (also the pre-commit hook; `git config core.hooksPath tools/hooks`): `for t in tests/test_*.py; do python3.14 -X utf8 $t || exit 1; done`
- Smoke, cold boot to the title: `TM2_FRAMES=4000 TM2_EVERY=200 TM2_KEYS="700-706:run;2500-2506:run" tools/run_emu.sh build/en/nadia_en.cue work/f/boot`
- Any script address in seconds: `PROBE=warp WARP=18:843A SCRIPTLOG=1 TM2_FRAMES=8000 TM2_EVERY=100 tools/run_emu.sh build/en/nadia_en.cue work/f/NAME`
  (module:address; `PIC=hex WARP=0` shows one picture, `TL=addr` starts its timeline there; header of `tools/lua/warp.lua`)
- Good entry points: 0:83B2 poem, 0:8531 opening recap, 0:8539 and 0:83E8 the other recaps, 0:80B6 load screen, 0:81C8 sound test, 1:8008 quiz,
  10:8000 .. 18:8000 chapters, 18:843A epilogue, 19:8005 staff roll, 20:8000 postcards. Entering in the middle can garble pictures.
- Contact sheet: `python3.14 $(python3 tools/skill.py)/scripts/sheet.py DIR --cols 6 --changed 0.01 --out F.png`
- Script listing: `python3 tools/vm.py 10`; picture timeline: `tools/timeline.py`; Japanese left in a build: `python3 -X utf8 tools/left.py`
- Release: `python3.14 -X utf8 tools/release.py 1.0` -> `dist/`
- Media: `python3 -X utf8 tools/capture.py` (footage), then `python3.14 -X utf8 tools/trailer.py shots|gif|preview|trailer`

## Paths
- `rom` -> the dump, never modified (`rom.sha1`); `work/t02.iso` = Track 2, 2048-byte sectors; `text/jp` (not in git) = extracted Japanese
- `text/en/NN.tsv` = script module NN, `picXX.tsv` = picture XX, `menu.tsv` = menu words. Row formats: headers of `tools/en.py`, `tools/pictext.py`
- Emulator: shared Mesen through `tools/mesen` (symlink). `Saves/` holds the user's saves of every game: test runs use their own .cue name.

## Rules
- No honorifics, full names, no abbreviations; everything in English, staff roll and picture text included. Lettering is always level.
- A subtitle needs an open text window: printing without one crashes the game (see `docs/re/README.md`).
- Nothing is pushed or released without the user's word. Publishing goes under second-save.
