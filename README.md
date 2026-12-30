# Nadia: The Secret of Blue Water (PC Engine), English translation

English fan translation of **Fushigi no Umi no Nadia: The Secret of Blue Water** (ふしぎの海のナディア, Hudson Soft, 1993,
Super CD-ROM²), the voiced adventure based on the anime series. One morning a strange island floats beside the one Nadia, Jean
and their friends are stranded on. A girl named Physis lives there, and so does a man who wants the Blue Water.

## Translation status

| Part | Status |
|---|---|
| Story, choices, menus, saves, sound test | English |
| Character quiz and general quiz | English, spoken questions and comments subtitled |
| Recaps, epilogue and other scenes with voices only | Japanese voices, English subtitles |
| Title logo, quiz title, grade cards, staff roll, "The End" | English (redrawn) |
| Songs; handwriting on the readers' postcards | Japanese |

A new translation from the Japanese, without honorifics.

## Applying the patch

You need your own dump of the Japanese disc. The zip holds two patches; use the one that fits your dump:

| Your dump | File to patch | Patch |
|---|---|---|
| Redump: a `.cue` and nine `.bin` | `Fushigi no Umi no Nadia - The Secret of Blue Water (Japan) (Track 2).bin`, SHA-1 `8f36c46ac3efc0b46dc6f284a8032341f73784cc` | `nadia-en-track2.xdelta` |
| One `.cue` and one `.bin` | the `.bin` | `nadia-en-single-bin.xdelta` |

Apply it with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or [xdelta3](https://github.com/jmacd/xdelta):

```
xdelta3 -d -s "old.bin" nadia-en-track2.xdelta "new.bin"
```

Give the result the name of the original file (keep a copy) and start the original `.cue`.

## Known issues

- Tested in the Mesen emulator only, not on real hardware, and not played through by hand from start to finish.
- Subtitles for lines without any written text were made from speech recognition, so a few may be slightly off.
- Some staff names and postcard senders are best readings of the kanji.
- The Japanese game can lock up when speech is skipped very fast in the village chapter; the translation does not change that.

## Building from source

Put the nine tracks and the `.cue` in `rom/` (see `rom.sha1`), then:

```
python3.14 -X utf8 tools/build.py          # build/en/nadia_en.cue
python3.14 -X utf8 tools/release.py 1.0    # dist/: patches and README
```

Needs Python 3 with Pillow and wla-dx (`wla-huc6280`, `wlalink`); xdelta3 for the release. How the disc works:
`docs/re/README.md`. The Japanese script is not in this repository.

Unofficial fan work, not affiliated with the game's owners. No game data is included; do not ask for ROMs or pre-patched
images. Translated with AI assistance (Claude) and checked in the emulator. Code: MIT. Fonts: `docs/fonts.md`.
