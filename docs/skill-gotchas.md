# Gotchas for the skill
- emulator-qa (PC Engine): Mesen's --timeout does not fire when the emulated CPU hangs; `run_emu.sh` kills it itself.
- emulator-qa: old frames stay in an output folder; a shorter run then shows frames of the run before. Clear the folder first.
- emulator-qa: warping into the middle of a chapter skips "stop the music, wait" and garbles pictures; that is not a bug of the build.
- graphics: a logo that fades in from sprites is there from the start in the colours of the background; draw it with the background's pixels.
- translation: a line that is spoken but has no text is only found by listing every voice clip and what plays it (whisper.cpp over the ADPCM works).
- translation: whisper writes "ご視聴ありがとうございました" for clips without speech.
