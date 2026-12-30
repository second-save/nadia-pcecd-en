"""timeline.py: the timelines of the picture files (kernel $5FA1): even op bytes, run by a task until op 1E.

walk(pic) -> {address: (op, argument bytes)} (address in the $8000 window), in the order they are reached.
0A n wait, 0E id voice (goes on when it ends), 12 ptr print, 14 n texts targets = menu, 16 ptr jump, 1E end.
usage: timeline.py ID ..      prints the voices, texts and menus of each picture"""
import re
import sys
from pathlib import Path

import pic

ROOT = Path(__file__).resolve().parents[1]
SIZE = {0x00: 3, 0x02: 3, 0x04: 4, 0x06: 3, 0x08: 8, 0x0A: 2, 0x0C: 6, 0x0E: 3, 0x10: 1, 0x12: 3, 0x14: 6, 0x16: 3, 0x18: 2, 0x1A: 3,
        0x1C: 3, 0x1E: 1, 0x20: 2, 0x22: 1, 0x24: 1, 0x26: 2, 0x28: 2, 0x2A: 2, 0x2C: 3, 0x2E: 6, 0x30: 3, 0x32: 2, 0x34: 3,
        0x36: 5, 0x38: 7, 0x3A: 2, 0x3C: 1, 0x3E: 5, 0x40: 8, 0x42: 8, 0x44: 1, 0x46: 6, 0x48: 6, 0x4A: 4, 0x4C: 4, 0x4E: 4,
        0x50: 1, 0x52: 1, 0x54: 1, 0x56: 3, 0x58: 3, 0x5A: 3, 0x5C: 1, 0x5E: 2}
START = re.compile(rb"\xa9(.)\x85\xf8\xa9(.)\x85\xf9\x20\xa1\x5f", re.S)


def w(b, a):
    return b[a - 0x8000] | b[a - 0x7FFF] << 8


def walk(b):
    todo, out = [m[1][0] | m[2][0] << 8 for m in START.finditer(b[:0x2000])], {}
    while todo:
        a = todo.pop(0)
        while a not in out:
            op = b[a - 0x8000]
            if op not in SIZE:  # read too far in a 5A table
                break
            out[a] = (op, bytes(b[a - 0x7FFF:a - 0x8000 + SIZE[op]]))
            if op == 0x14:
                n, t = b[a - 0x7FFF], w(b, a + 4)
                todo += [w(b, t + 2 * i) for i in range(n)]
            if op == 0x5A:  # wait for the script's op 11 n, go to target n
                t, k = w(b, a + 1), 0
                while k < 8 and 0x8000 <= w(b, t + 2 * k) < 0xC000 and b[w(b, t + 2 * k) - 0x8000] in SIZE and t + 2 * k not in out:
                    todo.append(w(b, t + 2 * k))
                    k += 1
            if op in (0x14, 0x1E, 0x5A):
                break
            a = w(b, a + 1) if op == 0x16 else a + SIZE[op]
    return out


def text(b, a):
    a -= 0x8000
    return b[a:b.index(0, a)].decode("cp932").replace("\n", "/").replace("\f", "^").replace("\u3000", " ")


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    for n in [int(x, 16) for x in sys.argv[1:]]:
        b = pic.picture(iso, n)
        ops = walk(b)
        for a, (op, arg) in ops.items():
            if op == 0x0E:
                print("%02X %04X voice %04X" % (n, a, arg[0] | arg[1] << 8))
            if op == 0x12:
                print("%02X %04X text  %s" % (n, a, text(b, arg[0] | arg[1] << 8)))
            if op == 0x14:
                t, r = w(b, a + 2), w(b, a + 4)
                print("%02X %04X menu  %s" % (n, a, " | ".join(text(b, w(b, t + 2 * i)) + " > %04X" % w(b, r + 2 * i) for i in range(arg[0]))))
