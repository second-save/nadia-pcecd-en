"""left.py: Japanese text still in a build (kernel, live strings of every script module, texts printed by every picture).

usage: python3 -X utf8 tools/left.py [DIR]    DIR = build/en; exit 1 if there is any.
Only strings something points to count: the free areas and the developers' leftovers on the rest of the disc are never shown."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bin2iso
import disc
import pic
import pictext
import timeline as tl
import vm

ROOT = Path(__file__).resolve().parents[1]
KERNEL = (0x12 * 2048, 0x4800)
RUN = re.compile(rb"(?:\x81[\x40-\xfc]|\x82[\x4f-\xf1]|\x83[\x40-\x96]|[\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){2,}")
KANA = re.compile("[ぁ-んァ-ヶー]")
JP = re.compile("[ぁ-んァ-ヶ一-龠]")
UNUSED = {"module 2", "module 3", "picture 0D"}      # developers' tests, nothing loads them
PICTURES = range(0x100)


def left(iso):
    return (x for x in everything(iso) if x[0] not in UNUSED)


def everything(iso):
    k = iso[KERNEL[0]:sum(KERNEL)]
    i = 0
    while m := RUN.search(k, i):
        t = m[0].decode("cp932", "ignore")
        if len(KANA.findall(t)) >= 4:
            yield "kernel", m.start(), t
            i = m.end()
        else:
            i = m.start() + 1
    for n in range(32):
        try:
            w = vm.Walk(vm.module(iso, n))
        except Exception:       # an empty slot
            continue
        for s in {*w.texts.values(), *(p for _, items in w.menus.values() for _, p in items)}:
            t = w.text(s).decode("cp932", "ignore")
            if JP.search(t):
                yield "module %d" % n, s, t
    for n in PICTURES:
        b = pic.picture(iso, n)
        if not any(b[:16]):
            continue
        for s in pictext.refs(bytes(b), n)[1]:
            t = tl.text(b, s + 0x8000)
            if JP.search(t):
                yield "picture %02X" % n, s, t


if __name__ == "__main__":
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/en"
    out = ROOT / "work/left.iso"
    bin2iso.convert(d / disc.DATA_TRACK.name, out, disc.PREGAP)
    found = list(left(out.read_bytes()))
    for name, at, t in found:
        print("%s:%04X %s" % (name, at, t[:60].replace("\n", "/")))
    print("%d left" % len(found))
    sys.exit(bool(found))
