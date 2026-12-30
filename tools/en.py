"""en.py: English text -> bytes. text/en/NN.tsv holds "id<TAB>English" (ids as in text/jp, "|" = forced new line, # comment).

wrap(text, px, lines) lays a page out, encode(text) gives the bytes. usage: en.py check   every line exists and fits"""
import sys
from pathlib import Path

import font

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "text/en"
WIDTH, LINES = 215, 3   # the dialogue window: 18 cells of 12 pixels, 3 lines


def table(name):
    out = {}
    path = EN / (name + ".tsv")
    if not path.exists():
        return out
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line or line[0] == "#":
            continue
        k, sep, v = line.partition("\t")
        assert sep and k not in out, "%s:%d: %s" % (path.name, n, line[:60])
        out[k] = v
    return out


def px(s):
    return sum(font.WIDTH[c] for c in s)


def wrap(text, width=WIDTH, lines=LINES):
    out = []
    for part in text.split("|"):
        cur = ""
        for word in part.split(" "):
            t = cur + " " + word if cur else word
            if cur and px(t) > width:
                out.append(cur)
                t = word
            cur = t
        out.append(cur)
    assert all(px(x) <= width for x in out), "word too wide: " + text
    assert len(out) <= lines, "%d lines: %s" % (len(out), " | ".join(out))
    return out


def encode(s):
    return bytes(ord(c) if c in "\n\f" else font.CODES[c] for c in s)
