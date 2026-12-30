"""Everything that can be checked without the emulator. The dump is needed in rom/. A second build goes to work/test."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import art
import bin2iso
import build
import disc
import en
import gfx
import left
import pic
import pictext
import script
import vm

orig = build.original()

# error codes: resealing untouched sectors gives the original bytes
raw = disc.DATA_TRACK.read_bytes()
for s in (0, 0x35, 3000):
    sec = bytearray(raw[(disc.PREGAP + s) * 2352:(disc.PREGAP + s + 1) * 2352])
    want = bytes(sec)
    sec[0x810:] = bytes(len(sec) - 0x810)
    disc.reseal(sec)
    assert bytes(sec) == want, s

# graphics: packing gives back what unpacking reads
for n in (0x11, 0xEB, 0xEF):
    b = pic.picture(orig, n)
    packs, maps = gfx.uses(b)
    for o, size, _ in packs.values():
        t, end = gfx.unpack(b, o, size)
        assert gfx.unpack(gfx.pack(t), 0, size)[0] == t
    for d in maps:
        w, h, cells, _ = gfx.unmap(b, d)
        for k in (0, 8):
            half = [c >> k & 255 for c in cells]
            assert gfx.stream(gfx.unstream(half) + b"\0", 0, w * h)[0] == half

# text: layout keeps every word, codes are one byte a letter
t = "Where is the brown fox? He waits… there, and \"nobody\" knows for how long. " * 4
p = pictext.pages(t.strip())
assert all(len(x) <= en.LINES and all(en.px(y) <= en.WIDTH for y in x) for x in p)
assert " ".join(y for x in p for y in x).split() == t.split()
assert pictext.pages("One.||Two.") == [["One."], ["Two."]]
assert len(en.encode("a…b\n")) == 4

# subtitles: typed out (27 letters a second) before the voice is over, or at most a second later
late = []
length = lambda v: orig[build.TABLES * 2048 + v] * 2048 / 8000
for f in sorted((ROOT / "text/en").glob("*.tsv")):
    for k, x in en.table(f.stem).items():
        if k[0] == "v" and x != "?" and len(x) / 27 > length(int(k[1:], 16)) + 1:
            late.append("%s %s %.1f s for %d letters" % (f.stem, k, length(int(k[1:], 16)), len(x)))
assert not late, "\n".join(late)

# the build: nothing changes outside the engine, the tables, the script modules and the pictures; no Japanese left
r = subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/build.py", "--out", ROOT / "work/test"], capture_output=True, text=True)
assert r.returncode == 0, r.stdout[-300:] + r.stderr[-1000:]
iso = ROOT / "work/test.iso"
bin2iso.convert(ROOT / "work/test" / disc.DATA_TRACK.name, iso, disc.PREGAP)
new = iso.read_bytes()
ok = set(range(build.KERNEL, build.KERNEL + 9)) | set(range(build.TABLES, build.TABLES + 4))
for n in script.MODULES:
    ok |= set(range(vm.FIRST + 8 * n, vm.FIRST + 8 * n + 8))
for n in range(0x100):
    ok |= set(range(pic.offset(n) // 2048, pic.offset(n) // 2048 + orig[0x32 * 2048 + 0x1000 + n]))
end = art.END_CARD // 2048
ok |= {end, end + 1}
changed = {s for s in range(len(new) // 2048) if new[s * 2048:(s + 1) * 2048] != orig[s * 2048:(s + 1) * 2048]}
assert changed <= ok, sorted(changed - ok)[:10]
found = list(left.left(new))
assert not found, found[:5]
print("build ok, %d sectors" % len(changed))
