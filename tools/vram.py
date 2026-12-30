"""vram.py: draw the BG and the sprites of a VRAM dump (tools/lua/vdump.lua) apart. usage: vram.py DIR FRAME [BATW]  -> DIR/bg.png spr.png + the sprite list"""
import sys
from pathlib import Path

from PIL import Image

d, f = Path(sys.argv[1]), int(sys.argv[2])
W = int(sys.argv[3]) if len(sys.argv) > 3 else 64
v, p, s = ((d / ("%s_%05d.bin" % (k, f))).read_bytes() for k in "vps")
w16 = lambda b, o: b[o] | b[o + 1] << 8
pal = [tuple(255 * (x >> k & 7) // 7 for k in (3, 6, 0)) for x in (w16(p, i * 2) for i in range(512))]
bg = Image.new("RGB", (W * 8, 512))
for i in range(W * 64):
    e = w16(v, i * 2)
    t = (e & 0xFFF) * 32
    if t + 32 > 65536:
        continue
    for y in range(8):
        r = [v[t + k + 2 * y] for k in (0, 1, 16, 17)]
        for x in range(8):
            c = sum((r[k] >> (7 - x) & 1) << k for k in range(4))
            bg.putpixel((i % W * 8 + x, i // W * 8 + y), pal[(e >> 12) * 16 + c] if c else pal[0])
bg.save(d / "bg.png")
sp = Image.new("RGB", (512, 512), (255, 0, 255))
for n in range(63, -1, -1):
    y, x, t, a = (w16(s, n * 8 + k) for k in (0, 2, 4, 6))
    y, x, t = (y & 1023) - 64, (x & 1023) - 32, (t & 0x7FF) >> 1
    cw, ch = 1 + (a >> 8 & 1), (1, 2, 4, 4)[a >> 12 & 3]
    if y <= -64 or y > 260 or x > 270:
        continue
    print("%2d x %d y %d tile %03X (vram %04X) %dx%d pal %d flags %04X" % (n, x, y, t, t * 64, cw * 16, ch * 16, a & 15, a))
    for cy in range(ch):
        for cx in range(cw):
            o = ((t & ~(cw - 1) & ~((ch - 1) << 1)) + cx + cy * 2) * 128
            for yy in range(16):
                r = [w16(v, o + 32 * k + 2 * yy) for k in range(4)] if o + 128 <= 65536 else [0] * 4
                for xx in range(16):
                    c = sum((r[k] >> (15 - xx) & 1) << k for k in range(4))
                    X = x + (cw * 16 - 1 - cx * 16 - xx if a & 0x800 else cx * 16 + xx)
                    if c and 0 <= X < 512 and 0 <= y + cy * 16 + yy < 512:
                        sp.putpixel((X, y + cy * 16 + yy), pal[256 + (a & 15) * 16 + c])
sp.save(d / "spr.png")
