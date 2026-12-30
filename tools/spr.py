"""spr.py: 16x16 sprite cells (128 bytes: 4 planes of 16 words) and pictures made of sprites.

A layout is a list of (x, y, tile, width, height, palette) as tools/vram.py prints it, tile = VRAM word address / 64."""


def cells(s):
    """(x, y, tile) of every 16x16 cell of a sprite"""
    x, y, t, w, h = s[:5]
    cw, ch = w // 16, h // 16
    t &= ~(cw - 1) & ~((ch - 1) << 1)
    return [(x + 16 * i, y + 16 * j, t + i + 2 * j) for j in range(ch) for i in range(cw)]


def get(data, o):
    out = []
    for y in range(16):
        r = [data[o + 32 * k + 2 * y] | data[o + 32 * k + 2 * y + 1] << 8 for k in range(4)]
        out.append([sum((r[k] >> (15 - x) & 1) << k for k in range(4)) for x in range(16)])
    return out


def put(data, o, rows):
    for y, row in enumerate(rows):
        for k in range(4):
            v = sum((c >> k & 1) << (15 - x) for x, c in enumerate(row))
            data[o + 32 * k + 2 * y:o + 32 * k + 2 * y + 2] = v.to_bytes(2, "little")
