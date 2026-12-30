"""release.py: build, patch, verify -> dist/nadia-pcecd-en-vX.zip (two xdeltas + README.txt).

usage: python3.14 -X utf8 tools/release.py 1.0
Two patches for the two common forms of the disc: Track 2 of a Redump dump, and all tracks in one .bin (what binmerge makes).
Stops if a test fails or a patch does not give the build back."""
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc

ROOT = Path(__file__).resolve().parents[1]
DIST, WORK, BUILT = ROOT / "dist", ROOT / "work", ROOT / "build/en"


def merge(folder, out):
    with open(out, "wb") as f:
        for n in range(1, 10):
            f.write((folder / ("%s (Track %d).bin" % (disc.NAME, n))).read_bytes())
    return out


def sums(p):
    b = p.read_bytes()
    return "%d bytes\n  MD5 %s\n  SHA-1 %s" % (len(b), hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest())


def patch(old, new, out):
    back = WORK / "check.bin"
    # -A: no file names of this machine in the header
    subprocess.run(["xdelta3", "-e", "-9", "-f", "-S", "none", "-A", "-s", old, new, out], check=True)
    subprocess.run(["xdelta3", "-d", "-f", "-s", old, out, back], check=True)
    same = back.read_bytes() == new.read_bytes()
    back.unlink()
    if not same:
        raise SystemExit("%s does not give the build back" % out.name)


def main():
    version = sys.argv[1]
    for t in sorted((ROOT / "tests").glob("test_*.py")):
        subprocess.run([sys.executable, "-X", "utf8", t], check=True)
    subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/build.py"], check=True)
    DIST.mkdir(exist_ok=True)
    new2 = BUILT / disc.DATA_TRACK.name
    old1, new1 = merge(disc.SRC, WORK / "single_jp.bin"), merge(BUILT, WORK / "single_en.bin")
    a, b = DIST / "nadia-en-track2.xdelta", DIST / "nadia-en-single-bin.xdelta"
    patch(disc.DATA_TRACK, new2, a)
    patch(old1, new1, b)
    readme = (ROOT / "docs/README-release.txt").read_text(encoding="utf-8").format(
        version=version, old2=sums(disc.DATA_TRACK), new2=sums(new2), old1=sums(old1), new1=sums(new1))
    old1.unlink()
    new1.unlink()
    out = DIST / ("nadia-pcecd-en-v%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(a, a.name)
        z.write(b, b.name)
        z.writestr("README.txt", readme.replace("\n", "\r\n"))
    print("%s, %d bytes" % (out, out.stat().st_size))


if __name__ == "__main__":
    main()
