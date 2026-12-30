"""art.py: the lettering drawn into pictures, redrawn in English (title logo, quiz title, grade cards, "The End").

apply(n, b) changes the bytearray of picture n in place and returns the end of the room left for strings (new packs grow down from
$4000). Colours are palette indices of the original art. Run with Pillow.
Colours and places were read off VRAM dumps (tools/lua/vdump.lua, tools/vram.py)."""
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import gfx
import spr

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "tools/fonts"
BRUSH, ROUND = FONTS / "ProtestRevolution-Regular.ttf", FONTS / "LilitaOne.ttf"
# (x, y, tile, width, height) of the sprites that carry the lettering, from tools/vram.py
LOGO = [(40, 40, 0x100, 32, 32), (72, 8, 0x110, 32, 32), (104, 8, 0x120, 32, 32), (136, 8, 0x130, 32, 32), (56, 8, 0x1A8, 16, 32),
        (72, 40, 0x114, 32, 32), (104, 40, 0x124, 32, 32), (136, 40, 0x134, 32, 32), (40, 72, 0x104, 32, 32), (72, 72, 0x118, 32, 32),
        (104, 72, 0x128, 32, 32), (136, 72, 0x138, 32, 32), (40, 104, 0x108, 32, 32), (72, 104, 0x11C, 32, 32),
        (104, 104, 0x12C, 32, 32), (136, 104, 0x13C, 32, 32), (168, 40, 0x140, 32, 32), (168, 72, 0x144, 32, 32),
        (168, 104, 0x148, 32, 16), (168, 120, 0x14A, 16, 16), (200, 72, 0x14C, 16, 32), (200, 40, 0x1A9, 16, 32),
        (168, 8, 0x10C, 32, 32), (200, 104, 0x1AD, 16, 16)]
RIGHTS = [(64, 200, 0x164, 32, 32), (96, 200, 0x168, 32, 32), (128, 200, 0x16C, 32, 32), (160, 200, 0x14D, 16, 32), (176, 208, 0x14B, 16, 16)]
QUIZ = [(32, 24, 0xC0, 32, 32), (64, 24, 0xD0, 32, 64), (96, 24, 0xE0, 32, 64), (64, 88, 0xD8, 32, 64), (96, 88, 0xE8, 32, 32),
        (96, 120, 0xEC, 32, 16), (128, 24, 0xF0, 32, 64), (128, 88, 0xF8, 32, 32), (128, 120, 0xEE, 32, 16), (160, 24, 0x100, 32, 64),
        (160, 88, 0x108, 32, 64), (192, 40, 0xC8, 16, 32), (48, 56, 0xC5, 16, 32), (208, 24, 0xC0, 16, 32), (192, 24, 0xC0, 16, 16),
        (208, 56, 0xC0, 16, 16), (192, 72, 0xCC, 16, 16), (192, 88, 0xCE, 16, 16)]
MENU = [(64, 176, 0xFC, 32, 32), (96, 176, 0x110, 32, 32), (128, 176, 0x114, 32, 32), (160, 176, 0x118, 32, 32)]
SMALL = {"S": ".### #... #... .##. ...# ...# ...# ###.", "O": ".##. #..# #..# #..# #..# #..# #..# .##.",
         "G": ".### #... #... #.## #..# #..# #..# .##.", "V": "#..# #..# #..# #..# #..# #..# .##. .##.", "I": "# # # # # # # #",
         "N": "#..# ##.# ##.# #.## #.## #..# #..# #..#", " ": ". . . . . . . .", "-": ".. .. .. ## ## .. .. .."}


class Packs:
    """The tile packs of a picture as one VRAM image, written back smaller or moved below $4000."""

    def __init__(self, b, descs):
        self.b, self.descs, self.top = b, descs, 0x4000
        self.vram = bytearray(0x10000)
        for d, at in descs.items():
            o, size = self.where(d)
            self.vram[at * 2:at * 2 + size] = gfx.unpack(b, o, size)[0]

    def where(self, d):
        b = self.b
        return (b[d] - 8) * 0x2000 + (b[d + 1] | b[d + 2] << 8) - 0x8000, b[d + 3] | b[d + 4] << 8

    def room(self, data):
        self.top -= len(data)
        assert not any(self.b[self.top - 16:self.top + len(data)]), "no room for art"
        self.b[self.top:self.top + len(data)] = data
        return self.top

    def store(self, d, data, size):
        o, old = self.where(d)
        if len(data) <= gfx.unpack(self.b, o, old)[1] - o:
            self.b[o:o + len(data)] = data
        else:
            o = self.room(data)
        self.b[d:d + 5] = bytes([8 + o // 0x2000]) + (0x8000 + o % 0x2000).to_bytes(2, "little") + size.to_bytes(2, "little")

    def save(self):
        for d, at in self.descs.items():
            o, size = self.where(d)
            new = bytes(self.vram[at * 2:at * 2 + size])
            if new != gfx.unpack(self.b, o, size)[0]:
                self.store(d, gfx.pack(new), size)
        return self.top


def canvas(vram, sprites):
    im = Image.new("L", (256, 256))
    for s in sprites:
        for x, y, t in spr.cells(s):
            im.paste(Image.frombytes("L", (16, 16), bytes(sum(spr.get(vram, t * 128), []))), (x, y))
    return im


def uncanvas(vram, sprites, im):
    done = {}
    for s in sprites:
        for x, y, t in spr.cells(s):
            c = im.crop((x, y, x + 16, y + 16)).tobytes()
            assert done.setdefault(t, c) == c, "shared cell %X at %d,%d" % (t, x, y)
            spr.put(vram, t * 128, [c[i:i + 16] for i in range(0, 256, 16)])


def word(s, font, size, w=None, h=None, fat=0):
    """1-bit mask of a word cropped to its ink, stretched to w x h"""
    f = ImageFont.truetype(str(font), size * 4)
    x0, y0, x1, y1 = f.getbbox(s)
    im = Image.new("L", (x1 - x0, y1 - y0))
    ImageDraw.Draw(im).text((-x0, -y0), s, 255, f)
    im = im.crop(im.getbbox())
    im = im.resize((w or im.width // 4, h or im.height // 4), Image.LANCZOS)
    im = im.point(lambda v: 255 * (v > 100 - 30 * fat))
    return im


def grow(m, n, square=False):
    m = pad(m, n)
    for i in range(n):
        a = m.filter(ImageFilter.MaxFilter(3))
        if not square and i % 2 == 0:  # a plus shape keeps corners round
            a = m
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a = ImageChops.lighter(a, ImageChops.offset(m, dx, dy))
        m = a
    return m


def pad(m, n):
    out = Image.new("L", (m.width + 2 * n + 2, m.height + 2 * n + 2))
    out.paste(m, (n + 1, n + 1))
    return out


def stamp(im, m, x, y, color, rings=()):
    """mask m with its corner at x, y; rings = [(pixels, colour)] drawn around it, widest first"""
    for n, c in rings:
        im.paste(c, (x - n - 1, y - n - 1), grow(m, n))
    im.paste(color, (x, y), m)


def sky(b):
    """The part of the title's background behind the logo; colours that do not take part in the fade become the closest one"""
    tiles = b""
    for d in (0x86B, 0x870, 0x875):
        o = (b[d] - 8) * 0x2000 + (b[d + 1] | b[d + 2] << 8) - 0x8000
        tiles += gfx.unpack(b, o, b[d + 3] | b[d + 4] << 8)[0]
    w, h, cells, _ = gfx.unmap(b, 0x2D1)
    im = Image.new("L", (w * 8, h * 8))
    for i, c in enumerate(cells):
        t = tiles[(c & 0x7FF) * 32:(c & 0x7FF) * 32 + 32]
        for y in range(8):
            for x in range(8):
                v = sum((t[k + 2 * y] >> (7 - x) & 1) << n for n, k in enumerate((0, 1, 16, 17)))
                im.putpixel((i % w * 8 + x, i // w * 8 + y), {0: 10, 1: 15, 2: 15, 3: 5, 4: 5, 7: 9, 12: 10}.get(v, v))
    return im.crop((42, 42, 214, 118))


def title(b):
    p = Packs(b, {0x87A: 0x4000, 0x87F: 0x5000, 0x884: 0x6000})
    im = Image.new("L", (256, 256))
    m = word("NADIA", BRUSH, 60, 172, 76, fat=2)
    # The logo is there from the start, every pixel in the colour of the sky behind it; then all these colours fade to the same white
    im.paste(sky(b), (42, 42), m)
    uncanvas(p.vram, LOGO, im)
    im = canvas(p.vram, RIGHTS)
    im.paste(0, (115, 211, 168, 224))
    x = 115
    ink = Image.new("L", (256, 256))
    for c in "-SOGO VISION-":
        rows = SMALL[c].split()
        for j, r in enumerate(rows):
            for i, v in enumerate(r):
                if v == "#":
                    ink.putpixel((x + i, 213 + j), 255)
        x += len(rows[0]) + (c != " ")
    assert x <= 169, x
    im.paste(9, (1, 1), ink.crop((0, 0, 255, 255)))
    im.paste(3, (0, 0), ink)
    uncanvas(p.vram, RIGHTS, im)
    return p.save()


def quiz(b):
    p = Packs(b, {0x921: 0x3000, 0x926: 0x4000})
    im = canvas(p.vram, QUIZ)
    stripe = im.crop((0, 26, 256, 27))
    for x0, y0, x1, y1 in ((48, 30, 208, 63), (66, 62, 172, 79), (72, 79, 166, 97), (110, 96, 192, 129)):
        for y in range(y0, y1):
            im.paste(stripe.crop((x0, 0, x1, 1)), (x0, y))
    x = 66
    for c, fill, side in zip("NADIA", (1, 2, 1, 2, 1), (2, 3, 2, 3, 2)):
        m = word(c, ROUND, 38, h=28)
        stamp(im, m, x + 1, 33, side, [(1, 4)])
        stamp(im, m, x, 32, fill)
        x += m.width + 5
    for s, y in (("The Secret of", 64), ("Blue Water", 80)):
        m = word(s, ROUND, 15)
        stamp(im, m, 119 - m.width // 2 + 1, y + 1, 13, [(1, 4)])
        stamp(im, m, 119 - m.width // 2, y, 12)
    x = 113
    for c, w, fill, side in (("Q", 22, 9, 10), ("U", 20, 9, 10), ("I", 12, 1, 2), ("Z", 14, 7, 8)):
        m = word(c, ROUND, 36, w, 28)
        stamp(im, m, x + 1, 99, side, [(1, 4)])
        stamp(im, m, x, 98, fill)
        x += w + 3
    uncanvas(p.vram, QUIZ, im)
    im = canvas(p.vram, MENU)
    ImageDraw.Draw(im).rectangle((66, 177, 189, 206), fill=2)
    ImageDraw.Draw(im).rectangle((67, 178, 188, 205), fill=3)
    for s, y, a, z in (("CHARACTER", 179, (11, 6), (12, 11)), ("GENERAL", 193, (5, 1), (7, 5))):
        m, q = word(s, ROUND, 12, h=9), word("QUIZ", ROUND, 12, h=9)
        x = 128 - (m.width + q.width + 7) // 2
        stamp(im, m, x, y + 1, a[0], [(2, a[1]), (1, 14)])
        stamp(im, q, x + m.width + 7, y + 1, z[0], [(2, z[1]), (1, 14)])
    uncanvas(p.vram, MENU, im)
    return p.save()


def retile(top, h, d, im, first, span, limit):
    """A whole background: the image as tiles (pack of descriptor d, first = tile 0) and as map (header h, old place span)"""
    b, w = top.b, im.width // 8
    new, index, out = bytearray(first), {}, []
    for i in range(w * im.height // 8):
        x, y = i % w * 8, i // w * 8
        t = bytearray(32)
        for yy in range(8):
            for xx in range(8):
                c = im.getpixel((x + xx, y + yy))
                for q, pl in enumerate((0, 1, 16, 17)):
                    t[pl + 2 * yy] |= (c >> q & 1) << (7 - xx)
        t = bytes(t)
        if t not in index:
            index[t] = len(new) // 32
            new += t
        out.append(index[t])
    assert len(new) <= limit, "tiles run into the next pack"
    top.store(d, gfx.pack(bytes(new)), len(new))
    lo, hi = gfx.unstream([c & 255 for c in out]), gfx.unstream([c >> 8 for c in out])
    at = span[0] if len(lo) + len(hi) <= span[3] - span[0] else top.room(lo + hi)
    b[at:at + len(lo + hi)] = lo + hi
    b[h:h + 4] = (at + 0x8000).to_bytes(2, "little") + (at + 0x8000 + len(lo)).to_bytes(2, "little")


def cards(b, maps, descs):
    """The four grade cards, 192x128 each: (map header, pack descriptor) in the order beginner, middle, high, full marks"""
    top = Packs(b, {})
    for k, (h, d) in enumerate(zip(maps, descs)):
        o, size = top.where(d)
        tiles, _ = gfx.unpack(b, o, size)
        w, ht, cells, span = gfx.unmap(b, h)
        im = Image.new("L", (192, 128))
        for i, c in enumerate(cells):
            t = tiles[32 * c:32 * c + 32]
            for y in range(8):
                r = [t[q + 2 * y] for q in (0, 1, 16, 17)]
                for x in range(8):
                    im.putpixel((i % w * 8 + x, i // w * 8 + y), sum((r[q] >> (7 - x) & 1) << q for q in range(4)))
        draw = ImageDraw.Draw(im)
        if k == 0:
            draw.rectangle((4, 28, 64, 82), fill=2)
            draw.rectangle((124, 28, 187, 82), fill=2)
            draw.rectangle((60, 98, 130, 118), fill=2)
            m = word("BEGINNER", ROUND, 22, 126, 19)
            stamp(im, m, 33, 102, 15)
        if k == 1:
            draw.rectangle((26, 32, 170, 96), fill=12)
            m = word("INTERMEDIATE", ROUND, 28, 128, 30)
            stamp(im, m, 32, 49, 14, [(3, 10), (1, 12)])
        if k == 2:
            draw.rectangle((24, 32, 164, 96), fill=10)
            m = word("ADVANCED", ROUND, 34, 130, 36)
            stamp(im, m, 31, 46, 15, [(4, 3), (2, 11)])
        if k == 3:
            draw.rectangle((10, 40, 180, 88), fill=3)
            m = word("PERFECT!", ROUND, 36, 144, 34)
            stamp(im, m, 24, 47, 4, [(4, 4), (3, 3), (2, 2)])
        retile(top, h, d, im, tiles[:32], span, 0x3000)
    return top.top


CELLS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 23, 24, 25, 26, 27, 29, 30, 31, 32, 33]


def end_tiles(v):
    """"The End" in the 38 tiles at the start of v (bytearray): 7 x 7 cells, of which 5 x 6 at the top left are free to draw in"""
    im = Image.new("L", (40, 48))
    for s, y in (("THE", 8), ("END", 29)):
        im.paste(15, (1, y), word(s, BRUSH, 28, 38, 18, fat=2))
    v[32:38 * 32] = bytes(37 * 32)
    for i, n in enumerate(CELLS):
        for yy in range(8):
            for xx in range(8):
                c = im.getpixel((i % 5 * 8 + xx, i // 5 * 8 + yy))
                for q, pl in enumerate((0, 1, 16, 17)):
                    v[32 * n + pl + 2 * yy] |= (c >> q & 1) << (7 - xx)
    assert not any(v[:32]), "the first cell is also the background"


def the_end(b):
    p = Packs(b, {0x3595: 0x5000})
    v = p.vram[0xA000:0xA000 + 38 * 32]
    end_tiles(v)
    p.vram[0xA000:0xA000 + 38 * 32] = v
    return p.save()


END_CARD = 0x4416 * 2048 + 0x3C62   # the staff roll reads the same tiles, not packed, from the file in place of voice 000F


def last_card(b):
    """The card that stays after the readers' postcards: title, chapter name with "The End", maker"""
    top, h, d = Packs(b, {}), 0x2DFE, 0x3A8C
    w, ht, _, span = gfx.unmap(b, h)
    im = Image.new("L", (w * 8, ht * 8))
    for s, font, px, y, wide, high in (("NADIA", BRUSH, 60, 24, 136, 48), ("The Secret of Blue Water", ROUND, 16, 80, None, None),
                                         ("The Mysterious Island", ROUND, 14, 112, None, None), ("The End", ROUND, 14, 136, None, None),
                                         ("Created and produced by", ROUND, 11, 192, None, None), ("HUDSON SOFT", ROUND, 11, 208, None, None)):
        m = word(s, font, px, wide, high)
        im.paste(15, (128 - m.width // 2, y), m)
    retile(top, h, d, im, bytes(32), span, 256 * 32)
    return top.top


def songs(b):
    """The staff roll drew two song titles, in Latin letters and Japanese brackets, as sprites: blank, picEF.tsv prints them."""
    p = Packs(b, {0x1581: 0x6000})
    p.vram[0xC000:0xC7A0] = bytes(0x7A0)
    return p.save()


def apply(n, b):
    if n == 0x10:
        return title(b)
    if n == 0x20:
        return quiz(b)
    if n in (0x28, 0x29):
        return cards(b, *card_list(b))
    if n == 0xED:
        return the_end(b)
    if n == 0x19:
        return last_card(b)
    if n == 0xEF:
        return songs(b)
    return 0x4000


def card_list(b):
    """(maps, packs) of the four cards: list entries "palette map pack FFFF" with the text of the card behind"""
    out = [(int.from_bytes(m[1], "little") - 0x8000, int.from_bytes(m[2], "little") - 0x8000)
           for m in re.finditer(rb"[\x38\x3A]\x81(..)(..)\xFF\xFF\x0C", bytes(b[:0x4000]), re.S)]
    assert len(out) == 4, out
    return zip(*out)


PICTURES = [0x10, 0x19, 0x20, 0x28, 0x29, 0xED, 0xEF]
