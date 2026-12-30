# Gotchas for the skill
- emulator-qa (PC Engine): Mesen's --timeout does not fire when the emulated CPU hangs; `run_emu.sh` kills it itself.
- emulator-qa: old frames stay in an output folder; a shorter run then shows frames of the run before. Clear the folder first.
- emulator-qa: warping into the middle of a chapter skips "stop the music, wait" and garbles pictures; that is not a bug of the build.
- graphics: a logo that fades in from sprites is there from the start in the colours of the background; draw it with the background's pixels.
- translation: a line that is spoken but has no text is only found by listing every voice clip and what plays it (whisper.cpp over the ADPCM works).
- translation: whisper writes "ご視聴ありがとうございました" for clips without speech.
- emulator-qa.md: a survey of pictures by their first frames misses cards at the end of a long timeline (the last card after the postcards was still Japanese); run the staff roll and every ending to a standstill and look at the last frame.
- graphics.md: text already in Latin letters can be sprites beside the printed text (song titles in the staff roll): compare each credit page with the original, not only the extracted strings.
- pipeline.md: a line id printed in two halves needs the count of new lines over both halves; one more than the window has scrolls the first letters away.
