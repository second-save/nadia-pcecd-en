# How the disc works
All sectors are 2048-byte sectors of Track 2 behind its 224-sector pregap (`work/t02.iso`). Track 9 holds a second copy that nothing reads.

| Sector | What |
|---|---|
| 0x12-0x1A | kernel, $4000-$87FF (script interpreter, windows, text, save menus). `tools/dis6280.py work/k.bin OFFSET ADDRESS COUNT` |
| 0x32-0x35 | bank $6C at $C000: byte N = length of voice N in sectors; +0x1000 = length of picture N; from $D800 free, holds our font and text engine |
| 0x36 + 8N | script module N, runs at $8000: 0 boot, 1 quiz, 10-18 chapters, 19 staff roll, 20 postcards; 2 and 3 are unused |
| 0x236 + 0x40N | picture N: code, timeline and packed graphics; offset X = $8000 + X, RAM banks $70-$7F |
| 0x4236 + 0x20N | voice N, OKI ADPCM 16 kHz; seconds = length * 2048 / 8000. "Voice" 000F = tiles for the end of the staff roll |

**Script** (`tools/vm.py`): 00 load module, 01 print, 02 menu, 07 native call, 09 voice (flag 80 go on, C0 wait, 60 CD track), 0C wait for the
voice, 0E wait, 10 picture, 11/12 step the picture, 33/34 call/return, 39 jump, 50 n timer. In the story the picture's timeline plays most voices
while the script prints the text.

**Timeline** (kernel $5FA1, `tools/timeline.py`): 0A wait (1/60 s), 0E voice, 10 wait for the script, 12 print, 14 menu, 16 jump, 2C native,
30/34/4C load (part of) a picture, 46/48 fade, 50 blank, 1E end. Op 34 writes the hidden half of the 64-cell map and shows it.

**Windows**: menu window struct $493C, text window struct $4944 (cells $4944, lines $4945, column $4948, row $4949). $4951/$4958 open both,
$497E closes them. Letter tiles are handed out downwards from ($3EBB) = $7F00; closing sets it back to base + size. Printing without an open window
overwrites video memory and crashes. Native ops must not call $76EC (yield).

**Text engine** (`tools/asm/vwf.s`, patches in `tools/build.py`): proportional font, one byte a letter, 3 lines of 215 pixels.

**Subtitles** (`tools/pictext.py`, `voice_subtitle` in `tools/build.py`): each voice becomes a jump to a stub that prints, turns pages by the length
of the clip and jumps back. Full pictures get a window of their own (`FULL`); moving close-ups stop rewriting the rows under it (`MOVES`).

**Graphics** (`tools/gfx.py`): tiles and maps packed by row masks; `tools/art.py` redraws title, quiz title, grade cards and "The End".
