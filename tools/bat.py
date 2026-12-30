"""bat.py DUMP.. : the background map of a VRAM dump (vdump.lua), 64 cells a row: rows, tile runs in use, blank tiles"""
import struct, sys
def runs(s):
    s, out = sorted(s), []
    for x in s:
        if out and out[-1][1] == x - 1: out[-1][1] = x
        else: out.append([x, x])
    return " ".join("%X-%X" % tuple(r) if r[0] != r[1] else "%X" % r[0] for r in out)
for f in sys.argv[1:]:
    w = struct.unpack("<32768H", open(f, "rb").read(65536))
    print(f)
    for y in range(64):
        r = w[y * 64:y * 64 + 64]
        print("%02d" % y, " ".join("%04X" % x for x in r[:34]) if len(set(r)) > 1 else "all %04X" % r[0])
    used = {x & 0x7FF for x in w[:4096]}
    print("tiles", runs(used))
    print("zero ", runs(t for t in range(256, 2048) if not any(w[t * 16:t * 16 + 16])))
