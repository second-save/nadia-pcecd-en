"""font.py: the proportional English font (tools/font/latin12.txt, hand-drawn for an earlier project, CC0).

Each glyph: 12 rows, one byte a row, leftmost pixel = bit 7. CODES: character -> byte 20-7F. WIDTH: character -> advance in
pixels (gap included). pad(n): blanks exactly n pixels wide. usage: python3 tools/font.py   prints the sheet"""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent / "font" / "latin12.txt"
# characters outside ASCII take ASCII codes the script does not need; 5C is the game's escape and has no glyph
EXTRA = {"“": "{", "”": "}", "…": "|", "—": "_", "«": "<", "»": ">", "\u2003": "^", "\u200a": "`"}
DRAWN = {
    "—": (7, {6: "######"}),
    "~": (7, {5: ".##..#", 6: "#..##."}),
    "[": (4, {r: "#.." for r in range(2, 9)} | {1: "###", 9: "###"}),
    "]": (4, {r: "..#" for r in range(2, 9)} | {1: "###", 9: "###"}),
    "=": (6, {5: "#####", 7: "#####"}),
    "«": (8, {3: "..#..#.", 4: ".#..#..", 5: "#..#...", 6: ".#..#..", 7: "..#..#."}),
    "»": (8, {3: "#..#...", 4: ".#..#..", 5: "..#..#.", 6: ".#..#..", 7: "#..#..."}),
    "\u2003": (16, {}),
    "\u200a": (1, {}),
}


def load():
    """{char: (advance, {row: pattern})}"""
    g, cur = {}, None
    for line in SRC.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        head, _, rest = line.partition(" ")
        if rest.isdigit() and not re.match(r"\d+(-\d+)?:", line):
            name = {"<sp>": " ", "<pad>": None}.get(head, head)
            cur = {}
            if name:
                g[name] = (int(rest), cur)
            continue
        rows, _, pat = line.partition(":")
        a, _, b = rows.partition("-")
        for r in range(int(a), int(b or a) + 1):
            cur[r] = pat
    g.update(DRAWN)
    return g


GLYPHS = load()
CODES = {chr(c): c for c in range(0x20, 0x7F) if chr(c) in GLYPHS and chr(c) not in [*EXTRA.values(), "\\"]}
CODES.update({k: ord(v) for k, v in EXTRA.items() if k in GLYPHS})
WIDTH = {ch: GLYPHS[ch][0] for ch in CODES}


def pad(n):
    assert n >= 0, n
    return "\u2003" * (n // 16) + " " * (n % 16 // 4) + "\u200a" * (n % 4)


def tables():
    """(96 widths, 96 * 12 glyph rows)"""
    w, rows = bytearray(96), bytearray(96 * 12)
    for ch, code in CODES.items():
        adv, pat = GLYPHS[ch]
        w[code - 0x20] = adv
        for r, p in pat.items():
            assert len(p.rstrip(".")) < adv or ch == " ", (ch, p, adv)
            rows[(code - 0x20) * 12 + r] = int(p.ljust(8, ".")[:8].replace("#", "1").replace(".", "0"), 2)
    return bytes(w), bytes(rows)


if __name__ == "__main__":
    w, rows = tables()
    for ch, code in sorted(CODES.items(), key=lambda x: x[1]):
        print("%r %02X w%d" % (ch, code, w[code - 0x20]))
        for r in range(12):
            print("  " + format(rows[(code - 0x20) * 12 + r], "08b").replace("0", ".").replace("1", "#"))
