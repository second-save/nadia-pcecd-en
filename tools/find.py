"""find.py HEX [HEX..]: every offset of a byte pattern in work/t02.iso (sector:offset too). ?? = any byte."""
import re
import sys
from pathlib import Path

d = (Path(__file__).resolve().parents[1] / "work/t02.iso").read_bytes()
for pat in sys.argv[1:]:
    toks = re.findall("..", pat.replace(" ", ""))
    rx = re.compile(b"".join(b"." if t == "??" else re.escape(bytes([int(t, 16)])) for t in toks), re.S)
    hits = [m.start() for m in rx.finditer(d)]
    print(pat, len(hits), " ".join("%X" % h for h in hits[:60]))
