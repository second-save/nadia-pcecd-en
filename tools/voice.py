"""voice.py: voice clips -> 16 kHz wav, and a Japanese transcript with whisper (a draft: check against the scene).

Clip N = sectors 0x4236 + 32 N of the data track, length in sectors at sector 0x32 + N; OKI/MSM5205 ADPCM, 4 bits, 16 kHz.
usage: voice.py ID ..      ids in hex; writes work/voice/ID.wav and prints "ID seconds text" """
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = next(Path.home().glob("develop/*/work/asr/ggml-large-v3-q5_0.bin"), None)
NAMES = ("ふしぎの海のナディア。ナディア、ジャン、マリー、キング、グランディス、サンソン、ハンソン、エレクトラ、ネモ船長、エアトン、ガーゴイル、"
         "イコリーナ、グラタン、ノーチラス号、ブルーウォーター、レッドノア、ガーフィッシュ、ネオ・アトランティス、クイズ、第１問。")
STEP = [16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209,
        230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552]
MOVE = [-1, -1, -1, -1, 2, 4, 6, 8]


def decode(b):
    v = i = 0
    out = bytearray()
    for byte in b:
        for n in (byte >> 4, byte & 15):
            s = STEP[i]
            d = s >> 3
            if n & 4:
                d += s
            if n & 2:
                d += s >> 1
            if n & 1:
                d += s >> 2
            v = max(-2048, min(2047, v - d if n & 8 else v + d))
            i = max(0, min(48, i + MOVE[n & 7]))
            out += (v * 15).to_bytes(2, "little", signed=True)
    return bytes(out)


def clip(iso, n):
    k = iso[0x32 * 2048 + n]
    return iso[(0x4236 + 32 * n) * 2048:(0x4236 + 32 * n + k) * 2048]


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    out = ROOT / "work/voice"
    out.mkdir(exist_ok=True)
    ids = [int(x, 16) for x in sys.argv[1:]]
    for n in ids:
        with wave.open(str(out / ("%04X.wav" % n)), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes(decode(clip(iso, n)))
    files = [str(out / ("%04X.wav" % n)) for n in ids]
    subprocess.run(["whisper-cli", "-m", MODEL, "-l", "ja", "-np", "-nt", "-mc", "0", "-sns", "-otxt", "--prompt", NAMES, *files], check=True,
                   capture_output=True)
    for n in ids:
        t = (out / ("%04X.wav.txt" % n)).read_text(encoding="utf-8")
        print("%04X %.1fs %s" % (n, len(clip(iso, n)) / 8000, " ".join(t.split())))
