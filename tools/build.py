"""build.py: original Track 2 + text/en -> build/en/ (a playable .cue; only Track 2 differs).

usage (Python with Pillow): python3.14 -X utf8 tools/build.py [--marker] [--allow-missing] [--out DIR]
    --marker         every page shows its own id (to see what each screen prints)
    --allow-missing  untranslated text stays Japanese instead of failing the build"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import art
import bin2iso
import check_rom
import disc
import en
import font
import pic
import pictext
import script
import vm

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "work/t02.iso"
KERNEL, TABLES = 0x12, 0x32     # first sectors: $4000 and $C000
# kernel address, original bytes, new bytes (names = labels of vwf.s); see docs/re/README.md
PATCHES = [
    (0x7BFE, "20FD7D", "20 fetch"),
    (0x7C0F, "A5100A65100A0A7DC13E", "A510187DC13EEAEAEAEA"),
    (0x7C31, "E610A510DDC33E900C", "20 advance EAEAEAEA900C"),
    (0x7B8F, "989DC33E", "20 limit EA"),
    (0x7C5B, "A9F0850AA900850BA9FF", "20 mask EAEAEAEAEAEAEA"),
    (0x7D99, "A5088510", "4C start EA"),
    (0x7993, "207A7D", "20 setpos"),
    (0x78EA, "A008B116F08F60", "4C pace EAEAEAEA"),
]

# kernel texts: address of the original's first byte, room, English. A list = menu whose pointers stand right before it.
KERNEL_TEXT = [
    (0x4FAB, 50, ["Load", "Back to title", "Save", "Resume game"]),
    (0x4FE5, 60, ["Load file 1", "Load file 2", "Load file 3", "Load file 4"]),
    (0x5029, 60, ["Save to file 1", "Save to file 2", "Save to file 3", "Save to file 4"]),
    (0x5065, 22, "\fCan't create a file."),
    (0x507B, 28, "\fThe file can't be read."),
    (0x5097, 14, "\fFinished."),
    (0x50A5, 22, "\fThere is no file."),
]


def kernel_text(d):
    k = KERNEL * 2048 - 0x4000
    for at, room, t in KERNEL_TEXT:
        assert d[k + at + room - 1] == 0, hex(at)
        b, ptr = b"", b""
        for x in [t] if isinstance(t, str) else t:
            ptr += (at + len(b)).to_bytes(2, "little")
            b += en.encode(x) + b"\0"
        assert len(b) <= room, (hex(at), len(b))
        if not isinstance(t, str):
            assert d[k + at - 8:k + at - 6] == ptr[:2]
            d[k + at - 8:k + at] = ptr
        d[k + at:k + at + room] = b.ljust(room, b"\0")


def original():
    check_rom.check()
    if not ISO.exists():
        ISO.parent.mkdir(exist_ok=True)
        bin2iso.convert(disc.DATA_TRACK, ISO, disc.PREGAP)
    return ISO.read_bytes()


def assemble(src):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        subprocess.run(["wla-huc6280", "-o", t / "a.o", src.name], cwd=src.parent, check=True)
        (t / "a.link").write_text("[objects]\n%s\n" % (t / "a.o"))
        subprocess.run(["wlalink", "-S", "-r", t / "a.link", t / "a.bin"], check=True, capture_output=True)
        sym = {}
        for line in (t / "a.sym").read_text().splitlines():
            p = line.split()
            if len(p) == 2 and ":" in p[0]:
                sym[p[1]] = int(p[0].split(":")[1], 16)
        return bytearray((t / "a.bin").read_bytes()), sym


def engine(d):
    code, sym = assemble(ROOT / "tools/asm/vwf.s")
    assert sym["code_end"] <= sym["widths"]
    w, rows = font.tables()
    for name, data in (("widths", w), ("font", rows)):
        code[sym[name] - 0xD800:sym[name] - 0xD800 + len(data)] = data
    o = TABLES * 2048 + 0x1800
    assert set(d[o + 4:o + 0x800]) == {0xFF} and len(code) == 0x800
    d[o + 4:o + 0x800] = code[4:]
    for at, old, new in PATCHES:
        o = KERNEL * 2048 + at - 0x4000
        old = bytes.fromhex(old)
        b = b"".join(sym[x].to_bytes(2, "little") if x in sym else bytes.fromhex(x) for x in new.split())
        assert d[o:o + len(old)] == old and len(b) == len(old), hex(at)
        d[o:o + len(b)] = b


class Pool:
    """Room for strings in a module: the original strings, then the unused end past the variables."""

    def __init__(self, areas):
        self.areas = [list(a) for a in areas]
        self.done = {}

    def put(self, b):
        if b not in self.done:
            for a in self.areas:
                if a[1] - a[0] > len(b):
                    self.done[b] = a[0]
                    a[0] += len(b) + 1
                    break
            else:
                raise SystemExit("no room left for strings: %d bytes" % len(b))
        return self.done[b]

    def left(self):
        return sum(b - a for a, b in self.areas)


def areas(w):
    """Free areas of a module: runs covered by strings of the script, and what lies behind the variables."""
    cov = bytearray(vm.SIZE)
    for s in {*w.texts.values(), *(p for _, items in w.menus.values() for _, p in items)}:
        n = len(w.text(s)) + 1
        cov[s - vm.BASE:s - vm.BASE + n] = b"\1" * n
    for a, (op, args, nxt) in w.ops.items():  # code wins over a string that overlaps it
        for i in range(a, nxt or a + 1):
            assert not cov[i - vm.BASE], hex(a)
    out, i = [], 0
    while i < vm.SIZE:
        j = i
        while j < vm.SIZE and cov[j] == cov[i]:
            j += 1
        if cov[i]:
            out.append((vm.BASE + i, vm.BASE + j))
        i = j
    var = max(a[2] | a[3] << 8 for op, a, _ in w.ops.values() if op == 0x31) + 32
    return sorted(out, key=lambda x: x[0] - x[1]) + [(max([var] + [e for _, e in out[-1:]]), 0xBF60)]


def voice_subtitle(m, w, pool, voice, t, seconds):
    """A scene that had only a voice: "09 voice C0" (play, wait for the end) -> "39 stub"; stub = start the voice (09 .. 80), print,
    turn pages by timer (50 frames, 0E), wait for the end (0C), 39 back. A voice the script does not wait for (80) stays that way."""
    def put(b):
        p = pool.put(b)
        m[p - vm.BASE:p - vm.BASE + len(b) + 1] = b + b"\0"
        return p.to_bytes(2, "little")

    at = [a for a, (op, args, _) in w.ops.items() if op == 9 and args[0] | args[1] << 8 == voice and args[2] & 0x80]
    assert at, "no voice %04X" % voice
    before = pictext.REDRAW
    if t.startswith("@"):   # "@column,row text": move the text window there (a picture that fills the screen)
        pos, t = t[1:].split(" ", 1)
        col, row = map(int, pos.split(","))
        before = pictext.SET % (col ^ 32, row) + pictext.AGAIN[:-1] + pictext.SET % (col, row) + before   # in both halves of the map
    pages = [en.encode("\n".join(x)) for x in pictext.pages(t)]
    for a in at:
        wait = w.ops[a][1][2] == 0xC0
        stub = bytes([9, voice & 255, voice >> 8, 0x80, 7]) + put(before)
        for k, x in enumerate(pages):
            stub += b"\x01" + put(b"\f" + x)
            if k < len(pages) - 1:
                f = int(seconds * pictext.RATE * len(x) / sum(map(len, pages)))
                stub += b"\x50\xF0\x0E" * (f // 240) + bytes([0x50, max(f % 240, 1), 0x0E])
        stub += (b"\x0C" if wait else b"") + b"\x39" + (a + 4).to_bytes(2, "little")
        m[a - vm.BASE:a - vm.BASE + 4] = b"\x39" + put(stub) + b"\0"


def module(d, n, a):
    o = (vm.FIRST + 8 * n) * 2048
    m = bytearray(d[o:o + vm.SIZE])
    w = vm.Walk(bytes(m))
    tab = en.table("%02d" % n)
    words = en.table("menu")
    pool = Pool(areas(w))
    new, missing = {}, []   # operand address -> bytes

    def text(key, jp, lines, width):
        if a.marker:
            return ["%02d:%s abcdefgh" % (n, key)]
        if key in tab:
            t = tab.pop(key)
        elif key[0] == "m" and jp in words:
            t = words[jp]
        else:
            missing.append("%02d:%s %s" % (n, key, jp[:30]))
            return None
        return en.wrap(t, width, lines)

    for key in [k for k in tab if k[0] == "v"]:
        voice_subtitle(m, w, pool, int(key[1:], 16), tab.pop(key), d[TABLES * 2048 + int(key[1:], 16)] * 2048 / 8000)
    used = set()
    for at, ops, strs, jp in script.pages(w):
        used |= set(ops)
        t = text("%04X" % at, jp, en.LINES, en.WIDTH)
        if t is None:
            for op, s in zip(ops, strs):
                new[op + 1] = w.text(s)
            continue
        tail = "\n" if jp.endswith("\n") and len(t) < en.LINES else ""
        head = "\f" if jp.startswith("\f") else ""
        new[at + 1] = en.encode(head + "\n".join(t) + tail)
        for op in ops[1:]:
            new[op + 1] = b""
    for at, s in w.texts.items():
        if at - 1 not in used:
            new[at] = w.text(s)
    for e, s, jp in script.menus(w):
        t = text("m%04X" % e, jp, 1, MENU_PX)
        new[e] = w.text(s) if t is None else en.encode(t[0])
    if not a.marker and tab:
        sys.exit("%02d: ids that do not exist: %s" % (n, " ".join(tab)))
    for at, b in sorted(new.items(), key=lambda x: -len(x[1])):
        p = pool.put(b)
        m[at - vm.BASE:at - vm.BASE + 2] = p.to_bytes(2, "little")
        m[p - vm.BASE:p - vm.BASE + len(b) + 1] = b + b"\0"
    d[o:o + vm.SIZE] = m
    return missing, pool.left()


MENU_PX = 104   # two columns of 9 cells


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    orig = original()
    d = bytearray(orig)
    engine(d)
    kernel_text(d)
    lost = []
    for n in script.MODULES:
        miss, left = module(d, n, a)
        lost += miss
        print("module %02d: %d bytes left" % (n, left))
    texts = {int(f.stem[3:], 16) for f in (ROOT / "text/en").glob("pic??.tsv")} | {*pictext.RECAPS, *pictext.FULL}
    for n in sorted(texts | set(art.PICTURES)):
        b = bytearray(pic.picture(orig, n))
        end = art.apply(n, b)
        left = pictext.insert(b, n, Pool, lambda v: orig[TABLES * 2048 + v] * 2048 / 8000, end) if n in texts else 0
        d[pic.offset(n):pic.offset(n) + len(b)] = b
        print("picture %02X: %d bytes left" % (n, left))
    v = d[art.END_CARD:art.END_CARD + 38 * 32]
    art.end_tiles(v)
    d[art.END_CARD:art.END_CARD + 38 * 32] = v
    if lost and not a.allow_missing:
        sys.exit("%d texts without English, first: %s" % (len(lost), lost[:5]))
    cue, k = disc.build(bytes(d), a.out or ROOT / ("build/marker" if a.marker else "build/en"), orig)
    print(cue, k, "sectors changed,", len(lost), "texts missing")
