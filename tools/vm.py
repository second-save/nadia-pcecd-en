"""vm.py: decode the script bytecode of a 16 KB module (sector 0x36 + 8 * N, CPU $8000-$BFFF).

walk(module) follows every jump, call and switch from $8000 and returns a Walk:
  ops     {addr: (op, args, next)}   texts  {operand addr: string addr} (op 01)
  menus   {struct addr: (table addr, [(entry addr, string addr), ..])} (op 02)   bad  [(addr, why)]
usage: vm.py N         list module N, strings decoded"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE, SIZE, FIRST = 0x8000, 0x4000, 0x36
ARGS = {0: 1, 1: 2, 2: 1, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 3, 0xA: 2, 0xB: 0, 0xC: 0, 0xD: 0, 0xE: 0, 0xF: 2, 0x10: 3,
        0x11: 1, 0x12: 1, 0x13: 2, 0x14: 0, 0x15: 2, 0x31: 4, 0x32: 2, 0x33: 2, 0x34: 0, 0x35: 0, 0x36: 0, 0x37: 0,
        0x38: 1, 0x39: 2, 0x3A: 1, 0x3B: 2, 0x3C: 1, 0x3D: 2, **{o: 0 for o in range(0x3E, 0x50)}}


def module(iso, n):
    o = (FIRST + 8 * n) * 2048
    return iso[o:o + SIZE]


class Walk:
    def __init__(self, mod, entries=(BASE,)):
        self.m = mod
        self.ops, self.texts, self.menus, self.bad, self.native = {}, {}, {}, [], set()
        todo, seen = [(e, None) for e in entries], set()
        while todo:
            pc, tab = todo.pop()
            while pc not in seen:
                if not BASE <= pc < BASE + SIZE:
                    self.bad.append((pc, "outside"))
                    break
                seen.add(pc)
                op = self.b(pc)
                if op == 0x30:
                    n = self.b(pc + 1)
                    targets = [self.w(pc + 3 + 3 * i) for i in range(n)] + [self.w(pc + 2 + 3 * n)]
                    self.ops[pc] = (op, tuple(self.b(pc + 2 + 3 * i) for i in range(n)) + tuple(targets), None)
                    todo += [(t, tab) for t in targets]
                    break
                k = ARGS.get(op) if op < 0x50 else (0 if op & 15 else 1)
                if k is None:
                    self.bad.append((pc, "op %02X" % op))
                    break
                a = self.m[pc + 1 - BASE:pc + 1 + k - BASE]
                nxt = pc + 1 + k
                self.ops[pc] = (op, tuple(a), nxt)
                if op == 0x31:
                    tab = a[0] | a[1] << 8
                elif op == 1:
                    self.texts[pc + 1] = a[0] | a[1] << 8
                elif op == 2:
                    todo += [(t, tab) for t in self.menu(pc, tab, a[0])]
                elif op == 7:
                    self.native.add(a[0] | a[1] << 8)
                elif op in (0x38, 0x3A, 0x3C, 0x39, 0x3B, 0x3D):
                    t = (nxt + (a[0] ^ 0x80) - 0x80) if op % 2 == 0 else a[0] | a[1] << 8
                    todo.append((t, tab))
                    if op < 0x3A:
                        break
                elif op == 0x33:
                    todo.append((a[0] | a[1] << 8, None))
                elif op in (0, 0x34):
                    break
                pc = nxt

    def b(self, a):
        return self.m[a - BASE] if BASE <= a < BASE + SIZE else 0

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def menu(self, pc, tab, idx):
        """Every entry of the menu at tab + idx: the mask only says which ones show at first (op 03/04 change it)."""
        if tab is None:
            self.bad.append((pc, "menu without table"))
            return []
        s = tab + idx
        t = self.w(s)
        others = [self.w(tab + 1 + 4 * i) for i in range(self.b(tab))]
        end = min([o for o in others if o > t], default=t + 64)
        items = []
        for e in range(t, end, 4):  # the last table ends where an entry stops jumping back into the code before it
            if not (tab - 0x1000 < self.w(e + 2) < tab and BASE < self.w(e) < BASE + SIZE and self.label(self.w(e))):
                break
            items.append((e, self.w(e)))
        self.menus[s] = (t, items)
        return [self.w(e + 2) for e, _ in items]

    def label(self, a):
        """A menu label: short, valid Shift-JIS, no control codes."""
        try:
            t = self.text(a).decode("cp932")
        except (UnicodeDecodeError, IndexError):
            return False
        return 0 < len(t) < 20 and min(t) >= " "

    def text(self, a):
        """Bytes of the string at a, without its 00."""
        e = a - BASE
        while self.m[e]:
            e += 2 if self.m[e] >= 0x80 else 1
        return bytes(self.m[a - BASE:e])


def show(b):
    return "".join(c if c >= " " else "<%02X>" % ord(c) for c in b.decode("cp932", "replace"))


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    w = Walk(module(iso, int(sys.argv[1], 0)))
    for a, (op, args, nxt) in sorted(w.ops.items()):
        t = show(w.text(w.texts[a + 1])) if op == 1 else ""
        print("%04X: %02X %s %s" % (a, op, " ".join("%02X" % x if x < 256 else "%04X" % x for x in args), t))
    for s, (t, items) in sorted(w.menus.items()):
        print("menu %04X table %04X" % (s, t), [show(w.text(p)) for _, p in items])
    print("native", [hex(x) for x in sorted(w.native)], "bad", [(hex(a), y) for a, y in w.bad])
