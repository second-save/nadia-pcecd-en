"""disc.py: write a modified 2048-byte data image back as Track 2, EDC/ECC (ECMA-130) regenerated for changed sectors.

build(iso, out_dir, orig) -> (path of the .cue in out_dir, changed sectors). The other tracks are symlinks to the original dump
(the release ships only an xdelta of Track 2; Track 9 is a second copy of the data that the game never reads)."""
import os
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "rom"
NAME = "Fushigi no Umi no Nadia - The Secret of Blue Water (Japan)"
DATA_TRACK = SRC / f"{NAME} (Track 2).bin"
PREGAP = 224  # sectors of pregap inside the Track 02 .bin

EDC = []
for i in range(256):
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC.append(e)
F = [0] * 256
B = [0] * 256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0)
    F[i] = j & 0xFF
    B[i ^ j & 0xFF] = i


def edc(data):
    e = 0
    for b in data:
        e = EDC[(e ^ b) & 0xFF] ^ (e >> 8)
    return e


def ecc_block(sec, major, minor, mmul, minc, dest):
    size = major * minor
    for ma in range(major):
        idx = (ma >> 1) * mmul + (ma & 1)
        a = b = 0
        for mi in range(minor):
            t = sec[12 + idx]
            idx += minc
            if idx >= size:
                idx -= size
            a ^= t
            b ^= t
            a = F[a]
        a = B[F[a] ^ b]
        sec[dest + ma] = a
        sec[dest + ma + major] = a ^ b


def reseal(sec):
    """Recompute EDC and ECC of a MODE1/2352 sector (bytearray) in place."""
    struct.pack_into("<I", sec, 0x810, edc(sec[0:0x810]))
    sec[0x814:0x81C] = bytes(8)
    ecc_block(sec, 86, 24, 2, 86, 0x81C)
    ecc_block(sec, 52, 43, 86, 88, 0x8C8)


def build(iso, out_dir, orig):
    """iso, orig: 2048-byte data images. Writes the changed sectors into a clone of Track 2."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    assert len(iso) == len(orig), "the data track keeps its size"
    track = out_dir / DATA_TRACK.name
    track.unlink(missing_ok=True)
    subprocess.run(["cp", "-c", DATA_TRACK.resolve(), track], check=True)  # APFS clone
    changed = 0
    with open(track, "r+b") as f:
        for c in range(0, len(iso), 1 << 20):  # whole megabytes first: nearly all of them are equal
            if iso[c:c + (1 << 20)] == orig[c:c + (1 << 20)]:
                continue
            for s in range(c // 2048, min(c + (1 << 20), len(iso)) // 2048):
                new = iso[s * 2048:(s + 1) * 2048]
                if new != orig[s * 2048:(s + 1) * 2048]:
                    f.seek((PREGAP + s) * 2352)
                    sec = bytearray(f.read(2352))
                    sec[16:2064] = new
                    reseal(sec)
                    f.seek((PREGAP + s) * 2352)
                    f.write(sec)
                    changed += 1
    for f in SRC.resolve().iterdir():
        dst = out_dir / f.name
        if f.suffix == ".bin" and f.name != DATA_TRACK.name and not dst.exists():
            os.symlink(f, dst)
    # a real file with its own name: emulators name the save after it, and a symlink would lead back to the original
    cue = out_dir / ("nadia_%s.cue" % out_dir.name)
    cue.write_bytes((SRC / f"{NAME}.cue").read_bytes())
    return cue, changed


if __name__ == "__main__":
    # self-check: resealing untouched sectors reproduces the original EDC/ECC
    raw = DATA_TRACK.read_bytes()
    for s in (0, 1, 0x35, 1000, 3000):
        o = (PREGAP + s) * 2352
        sec = bytearray(raw[o:o + 2352])
        reseal(sec)
        assert bytes(sec) == raw[o:o + 2352], s
    print("edc/ecc ok")
