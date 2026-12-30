"""script.py: the script as pages. A page = op 01s that follow each other with no jump into the middle; the build puts the
English of the whole page in its first op 01 and points the others at an empty string.

pages(module bytes) -> [(address of the first op, [op addresses], [string addresses], text)]
menus(module bytes) -> [(entry address, string address, text)]
usage: script.py [MODULE ..]     writes text/jp/NN.tsv (id, text; / = new line) for every module, or prints the ones given"""
import sys
from pathlib import Path

import vm

ROOT = Path(__file__).resolve().parents[1]
MODULES = [0, 1, *range(10, 19), 20]  # nothing loads 2 (written recap, its pictures are gone) and 3 (dev test); 19 has no text


def targets(w):
    t = set()
    for a, (op, args, nxt) in w.ops.items():
        if op in (0x38, 0x3A, 0x3C):
            t.add(nxt + (args[0] ^ 0x80) - 0x80)
        elif op in (0x33, 0x39, 0x3B, 0x3D):
            t.add(args[0] | args[1] << 8)
        elif op == 0x30:
            t |= set(args[len(args) // 2:])
    for _, items in w.menus.values():
        t |= {w.w(e + 2) for e, _ in items}
    return t


def pages(w):
    out, t = [], targets(w)
    for a in sorted(x - 1 for x in w.texts):
        s = w.texts[a + 1]
        body = w.text(s)
        if body in (b"\n", b"\f"):
            continue  # bare clear / new line, kept as it is
        if out and out[-1][1][-1] + 3 == a and a not in t:
            out[-1][1].append(a)
            out[-1][2].append(s)
        else:
            out.append((a, [a], [s]))
    return [(a, ops, strs, b"".join(w.text(s) for s in strs).decode("cp932")) for a, ops, strs in out]


def menus(w):
    seen = {}
    for _, items in sorted(w.menus.values()):
        for e, s in items:
            seen[e] = (e, s, w.text(s).decode("cp932"))
    return [seen[k] for k in sorted(seen)]


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    for n in [int(x) for x in sys.argv[1:]] or MODULES:
        w = vm.Walk(vm.module(iso, n))
        rows = ["%04X\t%s" % (a, t.replace("\n", "/").replace("\f", "^")) for a, _, _, t in pages(w)]
        rows += ["m%04X\t%s" % (e, t.replace("\n", "/")) for e, _, t in menus(w)]
        if sys.argv[1:]:
            print("\n".join(rows))
        else:
            (ROOT / "text/jp").mkdir(parents=True, exist_ok=True)
            (ROOT / ("text/jp/%02d.tsv" % n)).write_text("\n".join(rows) + "\n", encoding="utf-8")
            print(n, len(rows))
