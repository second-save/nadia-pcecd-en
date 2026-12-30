"""pictext.py: English text of the picture files (text/en/picXX.tsv) -> their bytes.

Rows: "OFFSET<TAB>text" replaces the string at that offset (every pointer to it is moved); "vNNNN<TAB>text" = subtitle for the voice
clip NNNN of the timeline, "vNNNN<TAB>?" = the last question again, "vNNNN<TAB>@C,R text" = with the window at column C, row R of the map; "tXXXX<TAB>text" = print it at the wait (0A) at address XXXX of the timeline. In a text "|" = new line, "=" at the start of a line centres it,
">N " goes on at pixel N.
A subtitle: the 3 bytes "0E voice" become "16 stub"; stub = "12 text, 0E voice, 16 back". A long one turns its pages while the
clip plays: "12 page, 2C START voice, 0A frames, 12 page, .., 2C MARK, 0E voice (now only waits for the end), 16 back". Pages that
do not fit under $4000 (file offset) lie in the unused end before $8000 and are fetched by "2C FETCH address bank, 12 BUFFER"."""
import re

import en
import font
import gfx
import pic
import timeline as tl

TABLES = {0xEF: (0x302, 0x34E), 0x1D: (0x21C, 0x220)}   # pointer tables outside the timeline
NAMES = 0x19    # postcards: upright names stand beside the card


# Recap pictures: only voices there, no text window. 13: it opens right at the start. 11 and 1B: video memory is full with their first
# six pictures; the window can open with the second one (its letters where the first was), from the seventh on it is in its usual place.
RECAPS = {0x13: None, 0x11: (0x9301, 0x93D0), 0x1B: (0x92FF, 0x93A8)}   # addresses of the ops "50" before pictures 2 and 7
FULL = {0xEB: (2, 1), 0x64: (2, 1)}     # pictures that fill the screen and close the window: open it over them, at this column and row
# Close-ups that move: every op 34 writes the hidden half of the map and shows it. From the address given here on they skip the first
# rows (only sky), so a caption drawn in both halves stays. The two halves must have been written in full before.
MOVES, TOP_ROWS = {0xEB: 0xAF43, 0x64: 0xAB05}, 4
# letters up by the size of the menu window, onto its tiles (it shows nothing meanwhile): the block below is not free. Closing sets the
# allocator to base + size, which is right again this way.
ONE_BLOCK = bytes.fromhex("18" "ADBD3E" "6980" "8DBD3E" "ADBF3E" "690A" "8DBF3E" "60")
PLACE = bytes.fromhex("A9228D4049A9358D4149A9228D4849A9358D4949")       # window at column 34, row 53
LOW = bytes.fromhex("207D70") + PLACE + bytes.fromhex("A9E08DBB3EA91E8DBC3E" "A9448516A9498517203679A5068D8627" "9C6127" "60")
SET = b"\xA9%c\x8D\x48\x49\xA9%c\x8D\x49\x49"          # column and row of the text window, from the next time it is drawn
AGAIN = bytes.fromhex("AD8627850620AB7960")      # draw the open window's map, with what it shows
TOP = bytes.fromhex("207E49" "A9008DBB3EA97F8DBC3E" "205149" "60")


def open_window(b, n, ops, stub):
    """Make a recap open a text window; needs room at offset `stub`, returns how much. A stub must not call $76EC (wait for the next
    frame): that only comes back to the top level of a task"""
    out = b.index(bytes.fromhex("207D70") + PLACE + bytes.fromhex("205149"))
    b[out + 1:out + 3] = bytes.fromhex("7E49")     # on the way out: close ours, then open as before
    code = bytearray()

    def add(x):
        code.extend(x)
        return (stub + 0x8000 + len(code) - len(x)).to_bytes(2, "little")

    if RECAPS[n] is None:
        assert b[3:6] == bytes.fromhex("206770")
        b[4:6] = add(bytes.fromhex("207D70") + PLACE + bytes.fromhex("20514960"))
    else:
        for at, native in zip(RECAPS[n], (LOW, TOP)):
            o = at - 0x8000
            k = 4 if b[o + 1] == 0x56 else 2       # "50, 56 tile" (blank the map) or "50, 54"
            assert b[o] == 0x50 and b[o + 1] in (0x54, 0x56) and (k == 4 or b[o + 2] == 0x4C)
            rest = b"" if k == 4 else b[o + 2:o + 6]
            jump = add(b[o:o + k] + b"\x2C" + add(native) + rest + b"\x16" + (at + k + len(rest)).to_bytes(2, "little"))
            b[o:o + 3] = b"\x16" + jump
        # each picture (or part of one, op 4C) wipes the map: draw the window again, before the fade in (op 48) or right away
        again = add(AGAIN)
        for a, (op, arg) in sorted(ops.items()):
            if op == 0x48 and a > RECAPS[n][0]:
                b[a - 0x8000:a - 0x7FFD] = b"\x16" + add(b"\x2C" + again + b"\x48" + arg + b"\x16" + (a + 6).to_bytes(2, "little"))
            if op == 0x4C and a > RECAPS[n][1] + 2 and ops[a + 4][0] != 0x48:
                b[a - 0x8000:a - 0x7FFD] = b"\x16" + add(b"\x4C" + arg + b"\x2C" + again + b"\x16" + (a + 4).to_bytes(2, "little"))
    b[stub:stub + len(code)] = code
    return len(code)


def open_over(b, n, stub):
    """The same for a picture of FULL, behind the call that blanks the map"""
    assert b[:6] == bytes.fromhex("207E49201A42")
    c, r = FULL[n]
    code = bytes.fromhex("201A42" "A9008DBB3EA97F8DBC3E") + bytes([0xA9, c, 0x8D, 0x40, 0x49, 0x8D, 0x48, 0x49, 0xA9, r, 0x8D, 0x41, 0x49, 0x8D, 0x49, 0x49]) \
        + bytes.fromhex("205149") + ONE_BLOCK
    b[stub:stub + len(code)] = code
    b[4:6] = (stub + 0x8000).to_bytes(2, "little")
    return len(code)


def line(s, width):
    if s.startswith("="):
        s = font.pad(max(0, (width - en.px(s[1:])) // 2)) + s[1:]
    out = ""
    for i, part in enumerate(re.split(r">(\d+) ", s)):
        out += font.pad(int(part) - en.px(out)) if i % 2 else part
    assert en.px(out) <= width, "too wide: " + s
    return out


def layout(t, width=en.WIDTH, lines=en.LINES):
    if "=" in t or ">" in t:
        rows = [line(x, width) for x in t.split("|")]
        assert len(rows) <= lines, t
        return rows
    return en.wrap(t, width, lines)


def refs(b, n):
    """{string offset: [offsets of its pointers]}, menu string offsets"""
    ops, out, menus = tl.walk(b), {}, set()
    for a, (op, _) in ops.items():
        if op == 0x12:
            out.setdefault(tl.w(b, a + 1) - 0x8000, []).append(a - 0x7FFF)
        if op == 0x14:
            t = tl.w(b, a + 2)
            for i in range(b[a - 0x7FFF]):
                out.setdefault(tl.w(b, t + 2 * i) - 0x8000, []).append(t + 2 * i - 0x8000)
                menus.add(tl.w(b, t + 2 * i) - 0x8000)
    lo, hi = TABLES.get(n, (0, 0))
    for i in range(lo, hi, 2):
        out.setdefault(tl.w(b, i + 0x8000) - 0x8000, []).append(i)
    return ops, out, menus


# native code the timelines call with op 2C; it reads its operands behind the op and skips them ($3F = timeline pointer)
START = bytes.fromhex("A003B13F85F8C8B13F85F9" "18A53F6902853F9002E640" "4C1454")     # start voice $F8/$F9, do not wait
MARK = bytes.fromhex("A695A9029DAD3B60")                                                # op 0E goes on as if it had started the clip
REDRAW = bytes.fromhex("9C612760")      # each new picture of a recap wipes the map: the next print must draw the window again
# copies a page to the buffer; its bytes 80-FF stand for two letters. a, b = tables of first and second letters - 80
FETCH = ("A003B13F85F8C8B13F85F9C8B13F85FA" "431048A5FA5310" "C282" "B1F8C8C980900D" "5AA8" "B9{a}9D{buf}E8" "B9{b}7A"
         "9D{buf}E8C900D0E4" "685310" "18A53F6903853F9002E64060")
BUFFER, RATE, LEAD = 176, 60, 30     # bytes; frames a second; frames before the voice is heard


def pages(t):
    """A subtitle as pages of at most three lines, cut between sentences where possible, or where the text has "||"""
    if "||" in t:
        return [y for x in t.split("||") for y in pages(x)]
    out, cur = [], ""
    for part in re.split(r"(?<=[.!?…\")]) ", t):
        both = (cur + " " + part).strip()
        if len(en.wrap(both, lines=99)) <= en.LINES:
            cur = both
            continue
        if cur:
            out.append(cur)
        rows = en.wrap(part, lines=99)
        while len(rows) > en.LINES:
            out.append(" ".join(rows[:en.LINES]))
            rows = rows[en.LINES:]
        cur = " ".join(rows)
    return [en.wrap(p) for p in out + [cur]]


def digrams(texts):
    """The 128 letter pairs that save most when every text is cut greedily from the left"""
    count = {}
    for t in texts:
        for i in range(len(t) - 1):
            count[t[i:i + 2]] = count.get(t[i:i + 2], 0) + 1
    best = sorted(count, key=lambda k: (-count[k], k))[:128]
    return {k: 128 + i for i, k in enumerate(best)}


def squeeze(t, pairs):
    out, i = bytearray(), 0
    while i < len(t):
        c = pairs.get(t[i:i + 2])
        out.append(c or t[i])
        i += 2 if c else 1
    return bytes(out)


def insert(b, n, pool_class, seconds, end=0x4000, say=lambda x: None):
    """b = bytearray of the picture file, changed in place; its room for strings stops at `end`, seconds(voice) = length of a clip. Returns the bytes left."""
    tab = en.table("pic%02X" % n)
    ops, ref, menus = refs(bytes(b), n)
    ids = [int(k, 16) for k in tab if k[0] not in "vt"]
    for i in ids:
        if i not in ref:  # printed by a table of ops the walk does not see
            ref[i] = [m.start() + 1 for m in re.finditer(re.escape(b"\x12" + (i + 0x8000).to_bytes(2, "little")), bytes(b[:0x4000]))]
        assert ref[i], "pic%02X %04X: no pointer" % (n, i)
    lost = [x for x in ref if x not in ids and pic.JP.search(tl.text(b, x + 0x8000))]
    assert not lost, "pic%02X: no English for %s" % (n, " ".join("%04X" % x for x in lost))
    free = [(i, b.index(0, i) + 1) for i in ids]
    if n == NAMES:  # the window beside a card: 6 cells wide and 11 lines high instead of 3 and 14; the one below: 14 instead of 12 cells
        assert b[0x71:0x7B] == bytes.fromhex("A9038D4449A90E8D4549") and b[0x9F:0xA1] == bytes.fromhex("A90C")
        b[0x72], b[0x77], b[0xA0] = 6, 11, 14
        b[0x8C], b[0x96] = 3, 3
    run = re.search(rb"\0{300,}\Z", bytes(b[:end]))
    if run:
        at = run.start() + 32
        free.append((at + (open_window(b, n, ops, at) if n in RECAPS else open_over(b, n, at) if n in FULL else 0), end))
    merged = []
    for s, e in sorted(free):
        if merged and merged[-1][1] >= s:
            merged[-1][1] = max(e, merged[-1][1])
        else:
            merged.append([s, e])
    if n == NAMES:
        at = merged[-1][0]
        code = bytes.fromhex("205849") + ONE_BLOCK[:-1] + bytes.fromhex("AD86278506" "4CAB79")      # and draw its map again
        for o in (0x81, 0xAF):
            assert b[o:o + 3] == bytes.fromhex("205849")
            b[o:o + 3] = b"\x20" + (at + 0x8000).to_bytes(2, "little")
        b[at:at + len(code)] = code
        merged[-1][0] += len(code)
    for s, e in merged[:-1] if run else merged:
        b[s:e] = bytes(e - s)
    pool = pool_class(merged)

    def store(data):
        p = pool.put(data)
        b[p:p + len(data) + 1] = data + b"\0"
        return p + 0x8000

    where = {}
    for i in ids:
        t = tab["%04X" % i]
        head = b"\f" if i not in menus and n != 0x1D else b""
        w, h = (en.WIDTH, en.LINES) if i not in menus else (203, 1)
        if n == NAMES:
            w, h = (215, 3) if "=" in t else (76, 11)
        where[i] = store(head + en.encode("\n".join(layout(t, w, h))))
        for r in ref[i]:
            b[r:r + 2] = where[i].to_bytes(2, "little")
    made = {}
    far = re.search(rb"\0{300,}\Z", bytes(b[:0x8000]))
    reserve = 44 * sum(op == 0x0E for op, _ in ops.values()) if far and 0x4000 <= far.start() < 0x7800 else 0   # room under $4000 for the ops

    def native(name, code):
        if name not in made:
            p = pool.put(code)
            b[p:p + len(code)] = code
            made[name] = (p + 0x8000).to_bytes(2, "little")
        return made[name]

    def show(text):
        """Timeline ops that print a page"""
        if pool.left() > reserve:
            return b"\x12" + store(text).to_bytes(2, "little")
        if "far" not in made:
            z = far.start() + 32
            made["far"] = pool_class([(max(z, x), x + 0x2000) for x in (0x4000, 0x6000) if x + 0x2000 > z])
            subs = [b"\f" + en.encode("\n".join(x)) for k, t in tab.items() if k[0] == "v" and t != "?" for x in pages(t)]
            made["pairs"] = digrams(subs)
            place = {}
            for k, size in (("buf", BUFFER), ("a", 128), ("b", 129)):
                place[k] = pool.put(bytes([255]) * size)
                assert place[k] >= 0x2000   # the lower half is mapped out while a page is copied
            for pair, c in made["pairs"].items():
                b[place["a"] + c - 128], b[place["b"] + c - 128] = pair
            made["buf"] = (place["buf"] + 0x8000).to_bytes(2, "little")
            native("fetch", bytes.fromhex(FETCH.format(buf=made["buf"].hex(), a=(place["a"] + 0x7F80).to_bytes(2, "little").hex(),
                                                       b=(place["b"] + 0x7F80).to_bytes(2, "little").hex())))
        assert len(text) < BUFFER
        text = squeeze(text, made["pairs"])
        p = made["far"].put(text)
        b[p:p + len(text) + 1] = text + b"\0"
        return b"\x2C" + made["fetch"] + (0x8000 + p % 0x2000).to_bytes(2, "little") + bytes([0x70 + p // 0x2000]) + b"\x12" + made["buf"]

    if n in MOVES:
        descriptor = {a: tl.w(b, a + 1) - 0x8000 for a, (op, _) in ops.items() if op in (0x30, 0x34)}
        keep = {tl.w(b, d + 0x8004) for a, d in descriptor.items() if a < MOVES[n]}
        cut = {}
        for a, d in sorted(descriptor.items()):
            if a < MOVES[n]:
                continue
            if d not in cut:
                old = tl.w(b, d + 0x8004)
                w, h, cells, _ = gfx.unmap(b, old - 0x8000)
                lo, hi = (gfx.unstream([c >> s & 255 for c in cells[w * TOP_ROWS:]]) for s in (0, 8))
                p = pool.put(bytes([1, len(cut)]) * ((9 + len(lo) + len(hi)) // 2)) if old in keep else old - 0x8000
                b[p:p + 8] = b"".join(x.to_bytes(2, "little") for x in (p + 0x8008, p + 0x8008 + len(lo))) + bytes([w, h - TOP_ROWS, 0, 0])
                b[p + 8:p + 8 + len(lo) + len(hi)] = lo + hi
                cut[d] = pool.put(b"%c" % (len(cut) + 1) * 10)
                b[cut[d]:cut[d] + 10] = b[d:d + 4] + (p + 0x8000).to_bytes(2, "little") + bytes([TOP_ROWS, 0]) + b"\xFF\xFF"
            b[a - 0x7FFF:a - 0x7FFD] = (cut[d] + 0x8000).to_bytes(2, "little")
    for k in [k for k in tab if k[0] == "t"]:
        a = int(k[1:], 16)
        z = a + 2 + tl.SIZE[b[a + 2 - 0x8000]]     # the wait is too short for the jump: the op behind it moves along
        assert ops[a][0] == 0x0A and ops[a + 2][0] != 0x16
        p = pool.put(b"\x2C" + native("redraw", REDRAW) + show(b"\f" + en.encode("\n".join(layout(tab[k])))) + b[a - 0x8000:z - 0x8000]
                     + b"\x16" + z.to_bytes(2, "little"))
        stub = next(x for x, q in pool.done.items() if q == p)
        b[p:p + len(stub)] = stub
        b[a - 0x8000:a - 0x7FFD] = b"\x16" + (p + 0x8000).to_bytes(2, "little")

    # which question is on screen at each voice: the last text printed before it in the timeline
    last = None
    for a in sorted(ops):
        op, arg = ops[a]
        if op == 0x12:
            last = tl.w(b, a + 1)
        if op != 0x0E:
            continue
        v = "v%04X" % (arg[0] | arg[1] << 8)
        t = tab.get(v)
        if not t:
            say("%02X %s" % (n, v))
            continue
        goto = b"\x16" + (a + 3).to_bytes(2, "little")
        if t == "?":
            stub = b"\x12" + last.to_bytes(2, "little") + b"\x0E" + arg + goto
        else:
            place = back = b""
            if t[0] == "@":
                pos, t = t[1:].split(" ", 1)
                place, back = (b"\x2C" + native("place%d,%d" % q, SET % q + REDRAW) for q in (tuple(map(int, pos.split(","))), (34, 53)))
            texts = [b"\f" + en.encode("\n".join(x)) for x in ([layout(t)] if "=" in t[:1] else pages(t))]
            stub = place + (b"\x2C" + native("redraw", REDRAW) if n in RECAPS or n in FULL else b"") + show(texts[0])
            if len(texts) > 1:
                n60 = [len(x) for x in texts]
                time = seconds(arg[0] | arg[1] << 8) * RATE
                stub += b"\x2C" + native("start", START) + arg
                for k, x in enumerate(texts[1:]):
                    f = int(time * n60[k] / sum(n60)) + (LEAD if not k else 0)
                    stub += b"\x0A\xF0" * (f // 240) + bytes([0x0A, max(f % 240, 1)]) + show(x)
                stub += b"\x2C" + native("mark", MARK)
            stub += b"\x0E" + arg + back + goto
        p = pool.put(stub)
        b[p:p + len(stub)] = stub
        b[a - 0x8000:a - 0x7FFD] = b"\x16" + (p + 0x8000).to_bytes(2, "little")
    used = {int(k[1:], 16) for k in tab if k[0] == "v"}
    have = {g[0] | g[1] << 8 for op, g in ops.values() if op == 0x0E}
    assert used <= have, "pic%02X: no such voice %s" % (n, used - have)
    return pool.left()
