"""pic.py: strings inside the picture files (their own code runs at $8000 and prints through the script's text windows).

strings(bytes) -> [(offset, [offsets of the pointers to it], text)]: cp932 text ended by 00 that a 16-bit pointer reaches.
usage: pic.py [ID ..]     writes text/jp/picXX.tsv (id = offset; / = new line, ^ = clear) for the pictures in USED, or prints"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USED = [0x14, 0x18, 0x19, 0x1D, *range(0x20, 0x33), 0xEF]   # every picture that holds text
FIRST = 0x236
CHARS = re.compile(rb"(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\n\f\x20-\x7e])+\0")
JP = re.compile("[\u3041-\u30ff\u4e00-\u9fff\uff10-\uff5a\u2026]")


def offset(n):
    return (FIRST + 0x40 * n) * 2048


def picture(iso, n):
    return iso[offset(n):offset(n) + iso[0x32 * 2048 + 0x1000 + n] * 2048]


def strings(b, limit=0x4000):
    refs = {}
    limit = min(limit, len(b))
    for i in range(limit - 1):
        a = (b[i] | b[i + 1] << 8) - 0x8000
        if 0 < a < limit:
            refs.setdefault(a, []).append(i)
    out, end = [], 0
    for a in sorted(refs):
        m = CHARS.match(b, a)
        if a < end or not m or any(a <= r < c for c in range(a + 1, m.end()) for r in refs.get(c, ())):
            continue  # not text, or the bytes of a pointer table read as text
        try:
            t = m[0][:-1].decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(JP.findall(t)) >= 2 and len(JP.findall(t)) >= .7 * len(t.replace("\u3000", "").strip()):
            out.append((a, refs[a], t))
            end = m.end()
    return out


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    for n in [int(x, 16) for x in sys.argv[1:]] or USED:
        rows = ["%04X\t%s" % (a, t.replace("\n", "/").replace("\f", "^")) for a, r, t in strings(picture(iso, n))]
        if sys.argv[1:]:
            print("\n".join("%02X:%s" % (n, r) for r in rows))
        else:
            (ROOT / ("text/jp/pic%02X.tsv" % n)).write_text("\n".join(rows) + "\n", encoding="utf-8")
