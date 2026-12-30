"""trailer.py: release media from the captures of the patched build (tools/capture.py -> work/cap/NAME, every 2nd frame).

usage: python3.14 -X utf8 tools/trailer.py shots | gif | trailer | preview
  shots   docs/media/NN_name.png
  gif     docs/media/nadia-en.gif, at most 1 MB
  trailer dist/nadia-pcecd-en-trailer.mp4, 1920x1080, 30 fps: the poem with its narration (track 5), then footage cut on the bars of the
          opening theme (track 6); clips marked True also play their voice clips, with the music turned down. preview = work/cap/cuts.png
Needs Pillow, ffmpeg and gifsicle."""
import os
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import disc
import voice

ROOT = Path(__file__).resolve().parents[1]
W, H, GW, FPS, RATE = 1920, 1080, 1440, 30, 59.826
BAR, FIRST = 4 * 0.4228, 0.40                       # bar length and first bar line of track 6, measured on its onsets
POEM_AT = 654                                       # capture frame at which track 5 starts (sound.txt)
POEM = [(790, 1130), (1740, 2130)]                  # the two parts of the poem that are shown; 2.2 s of silence before the theme are left out
DARK, TEAL, GOLD, WHITE = (6, 14, 34), (24, 110, 130), (255, 196, 84), (255, 255, 255)
FONT = ROOT / "tools/fonts/LilitaOne.ttf"

SHOTS = [("01_title", "title", 4000), ("02_poem", "opening", 1200), ("03_island", "ch10", 3010), ("04_ruins", "ruins", 1346),
         ("05_physis", "physis", 1120), ("06_goblin", "goblin", 2440), ("07_village", "village", 2136), ("08_airship", "airship", 2050),
         ("09_quiz", "quiz", 700), ("10_question", "p22", 1430), ("11_gratan", "p2B", 1320), ("12_staff_roll", "staff", 3420)]
GIF = [("title", 3640, 2), ("ch10", 2700, 5), ("physis", 800, 5), ("goblin", 2190, 4.6), ("p91", 1584, 1.6), ("p95", 740, .9),
       ("village", 1980, 2.8), ("airship", 2702, 1.6), ("quiz", 560, 1.4), ("p22", 560, 3), ("staff", 3340, 1.8)]


def shot(run, f):
    return Image.open(ROOT / ("work/cap/%s/f%06d.png" % (run, f // 2 * 2))).convert("RGB")


def sharp(im, w, h):
    """whole-pixel enlargement first, so the 4:3 stretch stays crisp"""
    return im.resize((im.width * 6, im.height * 5), Image.NEAREST).resize((w, h), Image.LANCZOS)


def game(run, f):
    out, x = Image.new("RGB", (W, H), DARK), (W - GW) // 2
    ImageDraw.Draw(out).rectangle((x - 6, 0, x + GW + 5, H), fill=TEAL)
    out.paste(sharp(shot(run, f), GW, H), (x, 0))
    return out


def card(*lines):
    im = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(im)
    for y in (90, H - 96):
        d.rectangle((0, y, W, y + 5), fill=TEAL)
    gap = 36
    y = (H - sum(s + gap for _, s, _ in lines) + gap) // 2
    for t, s, c in lines:
        font = ImageFont.truetype(str(FONT), s)
        assert d.textlength(t, font) < W - 80, t
        d.text((W // 2, y + s // 2), t, c, font, "mm")
        y += s + gap
    return im


def timeline():
    """([(what, frames, voices?)], frames before track 6): what = a card or (capture, first frame)"""
    cuts = [(("opening", a), round((b - a) / RATE * FPS), False) for a, b in POEM]
    start = sum(n for _, n, _ in cuts)
    lead = round(FIRST * FPS)
    small = lambda t: (t, 60, WHITE)
    bars = [(("opening", 2300), 1), (("opening", 2960), 2), (("opening", 4290), 1), (("opening", 5850), 1), (("title", 3616), 2),
            (card(("The whole story in English", 110, GOLD), small("translated from the Japanese")), 1),
            (("ch10", 2806), 2), (("ruins", 1248), 1), (("physis", 850), 3, True), (("goblin", 2176), 3, True),
            (card(("Original voices", 120, GOLD), small("with English text and subtitles")), 1),
            (("p91", 1582), 1), (("p91", 1850), 1), (("p95", 690), 1), (("village", 1970), 2, True), (("pB9", 1180), 1),
            (("airship", 2702), 1, True), (("airship", 4170), 1),
            (card(("Two quizzes", 120, GOLD), small("hosted by Nadia, Jean and the gang")), 1),
            (("quiz", 560), 1), (("p22", 640), 2), (("staff", 3330), 1),
            (card(("Nadia", 180, GOLD), ("The Secret of Blue Water", 90, WHITE), ("PC Engine CD, English patch v1.0", 70, WHITE),
                  ("github.com/second-save/nadia-pcecd-en", 66, GOLD), ("Fan translation by Second Save", 46, WHITE),
                  ("Patch only: bring your own copy of the game", 40, WHITE)), 3)]
    n, at = 0, 0
    for what, b, *v in bars:
        n += b
        end = round((FIRST + n * BAR) * FPS)
        cuts.append((what, end - at, bool(v)))
        at = end
    assert lead < cuts[2][1]
    return cuts, start


def voices(cuts, path):
    """the voice clips of the marked cuts, at the frame where the game starts each (sound.txt), as one 16 kHz track"""
    iso, at = (ROOT / "work/t02.iso").read_bytes(), 0
    out = bytearray(2 * 16000 * (sum(n for _, n, _ in cuts) // FPS + 1))
    for what, n, on in cuts:
        if on:
            clip = None
            for line in open(ROOT / ("work/cap/%s/sound.txt" % what[0])):
                q = line.split()
                if q[1] == "33":                    # load: length in sectors, ..., sector
                    clip = (int(q[7] + q[8], 16) - 0x4236) // 32
                if q[1] == "3C" and what[1] <= int(q[0]) < what[1] + n * RATE / FPS - 20:
                    pcm = voice.decode(voice.clip(iso, clip))
                    o = 2 * round((at / FPS + (int(q[0]) - what[1]) / RATE) * 16000)
                    room = 2 * round((at + n) / FPS * 16000) - o
                    print("voice %04X at %.1f s, %.1f of %.1f s heard" % (clip, o / 32000, min(room, len(pcm)) / 32000, len(pcm) / 32000))
                    out[o:o + min(room, len(pcm))] = pcm[:room]
        at += n
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", ""))
        w.writeframes(out)


def preview():
    cuts, _ = timeline()
    sheet = Image.new("RGB", (8 * 250, -(-2 * len(cuts) // 8) * 143))
    for k, (what, n, _) in enumerate(cuts):
        for j, i in enumerate((6, n - 3)):
            im = game(what[0], what[1] + round(i * RATE / FPS)) if isinstance(what, tuple) else what
            q = 2 * k + j
            sheet.paste(im.resize((248, 140)), (q % 8 * 250, q // 8 * 143))
    sheet.save(ROOT / "work/cap/cuts.png")


def trailer():
    cuts, start = timeline()
    total, out, vo = sum(n for _, n, _ in cuts) / FPS, ROOT / "dist/nadia-pcecd-en-trailer.mp4", ROOT / "work/cap/voices.wav"
    voices(cuts, vo)
    track = lambda n: str(disc.SRC / ("%s (Track %d).bin" % (disc.NAME, n)))
    parts = [(5, (a - POEM_AT) / RATE, (b - a) / RATE) for a, b in POEM] + [(6, 0, total - start / FPS)]
    inputs, graph = [], ""
    for i, (t, a, length) in enumerate(parts):
        inputs += ["-f", "s16le", "-ar", "44100", "-ac", "2", "-skip_initial_bytes", str(round(a * 44100) * 4), "-t", str(length), "-i", track(t)]
        fade = 4 if t == 6 else .25
        graph += "[%d:a]apad,atrim=0:%f,afade=in:d=%s,afade=out:st=%f:d=%s[a%d];" % (i + 1, length, .01 if t == 6 else .1, length - fade, fade, i)
    graph += ("[a0][a1][a2]concat=n=3:v=0:a=1[m];[4:a]aresample=44100,aformat=channel_layouts=stereo,apad,volume=6dB,asplit[v][k];"
              "[m][k]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=500[d];"
              "[d][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                          "-r", str(FPS), "-i", "-", *inputs, "-i", str(vo), "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
                          "-t", str(total), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H))
    for k, (what, n, _) in enumerate(cuts):
        for i in range(n):
            im = game(what[0], what[1] + round(i * RATE / FPS)) if isinstance(what, tuple) else what
            a = min((i + 1) / 10 if k == 0 else 1, (n - i) / 25 if k == len(cuts) - 1 else 1)
            p.stdin.write((Image.blend(black, im, a) if a < 1 else im).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    print(out, "%.1f s" % total, out.stat().st_size)


def shots():
    (ROOT / "docs/media").mkdir(exist_ok=True)
    for name, run, f in SHOTS:
        sharp(shot(run, f), 640, 480).quantize(256, dither=Image.NONE).save(ROOT / ("docs/media/%s.png" % name), optimize=True)


def gif():
    out, raw, step = ROOT / "docs/media/nadia-en.gif", ROOT / "work/cap/raw.gif", 6       # 10 pictures a second
    fr = [sharp(shot(r, f + i * step), 400, 300) for r, f, s in GIF for i in range(round(s * 60 / step))]
    pal = Image.new("RGB", (1600, 1200))
    for i in range(16):
        pal.paste(fr[i * len(fr) // 16], (i % 4 * 400, i // 4 * 300))
    pal = pal.quantize(256)
    fr = [x.quantize(palette=pal, dither=Image.NONE) for x in fr]
    fr[0].save(raw, save_all=True, append_images=fr[1:], duration=100, loop=0)
    for lossy in range(0, 201, 20):
        subprocess.run(["gifsicle", "-O3", "--lossy=%d" % lossy, raw, "-o", out], check=True, stderr=subprocess.DEVNULL)
        if os.path.getsize(out) <= 1_000_000:
            return print(out, os.path.getsize(out), "lossy", lossy, len(fr), "pictures")
    raise SystemExit("the GIF is over 1 MB: shorten it")


if __name__ == "__main__":
    {"shots": shots, "gif": gif, "trailer": trailer, "preview": preview}[sys.argv[1]]()
