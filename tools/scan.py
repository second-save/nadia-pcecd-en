"""scan.py: list Shift-JIS runs of the data track -> work/scan.tsv (offset, bytes before, text).

usage: python3 -X utf8 tools/scan.py [MIN_CHARS]
A run = consecutive valid double-byte codes and printable ASCII; it must hold MIN_CHARS (default 2) double-byte
characters, most of them kana or common punctuation or level-1 kanji. For recon; the extractor proper is extract.py."""
import mmap
import re
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "work/t02.iso"
STEP = 8 << 20


def valid_pairs():
    """Regex alternation of every double-byte code cp932 can decode, grouped by lead byte."""
    out = []
    for a in [*range(0x81, 0xA0), *range(0xE0, 0xEB)]:
        ok = []
        for b in range(0x40, 0xFD):
            try:
                if b != 0x7F and len(bytes([a, b]).decode("cp932")) == 1:
                    ok.append(b)
            except UnicodeDecodeError:
                pass
        if ok:
            out.append(re.escape(bytes([a])) + b"[" + b"".join(b"\\x%02x" % b for b in ok) + b"]")
    return b"|".join(out)


PAIR = valid_pairs()
RUN = re.compile(b"(?:[\\x20-\\x7e]|" + PAIR + b")+")
WIDE = re.compile(b"[\\x20-\\x7e]+|((?:" + PAIR + b"))")


def part(job):
    start, least = job
    out = []
    with open(ISO, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
        # a run belongs to the part it starts in: skip one already open at the border, follow the last one past the end
        for m in RUN.finditer(d, start):
            s, e = m.span()
            if s >= start + STEP:
                break
            if e - s < 2 * least:
                continue
            leads = [w[0] for w in WIDE.findall(m.group()) if w]
            good = sum(0x81 <= a <= 0x83 or 0x88 <= a <= 0x97 for a in leads)
            if len(leads) >= least and good >= len(leads) * 0.8 and len(leads) * 2 >= (e - s) * 0.5:
                out.append((s, e, d[max(0, s - 4):s].hex(" "), m.group().decode("cp932")))
    return out


if __name__ == "__main__":
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    done = 0
    with Pool(6) as pool, open(ROOT / "work/scan.tsv", "w", encoding="utf-8") as f:
        for rows in pool.imap(part, [(a, least) for a in range(0, ISO.stat().st_size, STEP)]):
            for s, e, before, t in rows:
                if s >= done:  # the tail of a run that the previous part already listed
                    f.write("%06X\t%s\t%s\n" % (s, before, t))
                    done = e
