"""gfx.py: the packed graphics of the picture files.

Tiles (32 bytes: 4 planes of 8 rows, plane 0/1 interleaved, then 2/3): 4 mask bytes, one bit per row, then a byte for every row
that differs from the row before it. Map: header (low stream, high stream, width, height); a stream = groups of a mask byte and
the bytes that change. Palette n: 18 bytes = two halves of (mask of the ninth bits, 8 low bytes).
unpack/pack, unmap/remap work on bytes; uses(pic) finds the packs, maps and palettes that a picture's code names.
usage: gfx.py ID ..   lists them and writes work/gfx/ID_<pack>.png"""
import re
import sys
from pathlib import Path

import pic

ROOT = Path(__file__).resolve().parents[1]
ORDER = [0, 2, 4, 6, 8, 10, 12, 14, 1, 3, 5, 7, 9, 11, 13, 15]
ORDER += [x + 16 for x in ORDER]


def unpack(b, o, size):
    out = bytearray(size)
    for t in range(0, size, 32):
        mask, o, last = b[o:o + 4], o + 4, 0
        for i in range(32):
            if mask[i >> 3] << (i & 7) & 0x80:
                last, o = b[o], o + 1
            out[t + ORDER[i]] = last
    return bytes(out), o


def pack(d):
    out = bytearray()
    for t in range(0, len(d), 32):
        mask, body, last = bytearray(4), bytearray(), 0
        for i in range(32):
            v = d[t + ORDER[i]]
            if v != last:
                mask[i >> 3] |= 0x80 >> (i & 7)
                body.append(v)
                last = v
        out += mask + body
    return bytes(out)


def stream(b, o, n):
    out = []
    while len(out) < n:
        mask, o, last = b[o], o + 1, 0   # every group starts from 0 again
        for i in range(8):
            if len(out) < n:
                if mask << i & 0x80:
                    last, o = b[o], o + 1
                out.append(last)
    return out, o


def unstream(v):
    out = bytearray()
    for i in range(0, len(v), 8):
        mask, body, last = 0, bytearray(), 0
        for k, x in enumerate(v[i:i + 8]):
            if x != last:
                mask |= 0x80 >> k
                body.append(x)
                last = x
        out += bytes([mask]) + body
    return bytes(out)


def unmap(b, o):
    lo, hi, w, h = (b[o + i] | b[o + i + 1] << 8 for i in (0, 2, 4, 6))
    h, w = b[o + 5], b[o + 4]
    a, x = stream(b, lo - 0x8000, w * h)
    c, y = stream(b, hi - 0x8000, w * h)
    return w, h, [p | q << 8 for p, q in zip(a, c)], (lo - 0x8000, x, hi - 0x8000, y)


def color(b, o):
    out = []
    for h in (0, 9):
        for i in range(8):
            v = b[o + h + 1 + i] | (b[o + h] << i & 0x80) << 1
            out.append(tuple(255 * x // 7 for x in (v >> 3 & 7, v >> 6, v & 7)))
    return out


def uses(b):
    """packs {descriptor offset: (file offset, size, vram word address)}, maps {header offset: (x, y, add)}"""
    packs, maps = {}, {}
    for m in re.finditer(rb"\xa9(.)\x85\xf8\xa9(.)\x85\xf9\xa9(.)\x85\xfa\xa9(.)\x85\xfb(?:\xa9.\x85.)*\x20\xab\x71", b[:0x4000], re.S):
        d = (m[1][0] | m[2][0] << 8) - 0x8000
        if 0 < d < 0x4000 and 8 <= b[d] < 8 + len(b) // 0x2000 + 1:  # bank 8 = start of the picture
            packs[d] = ((b[d] - 8) * 0x2000 + (b[d + 1] | b[d + 2] << 8) - 0x8000, b[d + 3] | b[d + 4] << 8, m[3][0] | m[4][0] << 8)
    for m in re.finditer(rb"\xa9(.)\x85\xfe\xa9(.)\x85\xff\xa9(.)\x85\xf8\xa9(.)\x85\xf9(?:\x62|\xa9(.))\xa2(.)\x20\xe4\x6e", b[:0x4000], re.S):
        maps[(m[1][0] | m[2][0] << 8) - 0x8000] = (m[3][0], m[4][0], (m[5] or b"\0")[0] | m[6][0] << 8)
    return packs, maps


def render(tiles, w, pal=None):
    from PIL import Image
    n = len(tiles) // 32
    im = Image.new("RGB", (w * 8, (n + w - 1) // w * 8))
    px = im.load()
    for t in range(n):
        for y in range(8):
            p = [tiles[t * 32 + k + 2 * y] for k in (0, 1, 16, 17)]
            for x in range(8):
                c = sum((p[k] >> (7 - x) & 1) << k for k in range(4))
                px[t % w * 8 + x, t // w * 8 + y] = pal[c] if pal else (c * 17,) * 3
    return im


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    out = ROOT / "work/gfx"
    out.mkdir(exist_ok=True)
    for n in [int(x, 16) for x in sys.argv[1:]]:
        b = pic.picture(iso, n)
        packs, maps = uses(b)
        for d, (o, size, at) in packs.items():
            t, end = unpack(b, o, size)
            assert unpack(pack(t), 0, size)[0] == t
            print("%02X pack %04X: file %05X-%05X size %04X vram %04X %s" % (n, d, o, end, size, at, "same" if pack(t) == b[o:end] else "DIFF"))
            render(t, 32).save(out / ("%02X_%04X.png" % (n, d)))
        for d, use in maps.items():
            w, h, cells, span = unmap(b, d)
            print("%02X map %04X: %dx%d at %d,%d +%04X  %s" % (n, d, w, h, *use, " ".join("%05X" % x for x in span)))
