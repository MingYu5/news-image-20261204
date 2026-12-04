#!/usr/bin/env python3
"""news-image-20261204: draws a 1024x1024 PNG poster summing up the world news
of Friday, 4 December 2026. Python 3.13 standard library only, no network,
fully deterministic: the same bytes on every run.

Layout: navy header naming the day, a 2x3 grid of the day's biggest stories
(each with a hand-drawn pictogram, a short headline and one factual sub-line),
and a footer strip with three more stories plus sources.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER   = (246, 241, 231)
NAVY    = (16, 32, 54)
NAVY2   = (24, 48, 78)
GOLD    = (212, 164, 52)
WHITE   = (255, 255, 255)
INK     = (22, 30, 40)
GREY    = (84, 94, 106)
RED     = (186, 52, 44)
BLUE    = (43, 108, 178)
TEAL    = (28, 140, 132)
ORANGE  = (226, 110, 34)
BROWN   = (122, 82, 52)
LIGHT   = (233, 227, 214)
CELL    = (255, 255, 255)

# ---------------------------------------------------------------- canvas
px = bytearray(W * H * 3)
for i in range(0, W * H * 3, 3):
    px[i], px[i + 1], px[i + 2] = PAPER


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        px[o], px[o + 1], px[o + 2] = c


def rect(x, y, w, h, c):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        o = (yy * W + x0) * 3
        for xx in range(x0, x1):
            px[o], px[o + 1], px[o + 2] = c
            o += 3


def hline(x, y, w, c, t=1):
    rect(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    rect(x, y, t, h, c)


def line(x0, y0, x1, y1, c, t=1):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        for a in range(t):
            for b in range(t):
                set_px(x0 + a, y0 + b, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, c, fill=True):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d2 = (xx - cx) ** 2 + (yy - cy) ** 2
            if fill:
                if d2 <= r * r:
                    set_px(xx, yy, c)
            else:
                if abs(d2 - r * r) <= r * 2:
                    set_px(xx, yy, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(cy - ry, cy + ry + 1):
        for xx in range(cx - rx, cx + rx + 1):
            v = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
            if 0.72 <= v <= 1.05:
                set_px(xx, yy, c)


def tri(x0, y0, x1, y1, x2, y2, c):
    ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
    for yy in range(ymin, ymax + 1):
        xs = []
        for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0)):
            if ay == by:
                continue
            if min(ay, by) <= yy < max(ay, by):
                xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        if len(xs) >= 2:
            a, b = int(min(xs)), int(max(xs))
            hline(a, yy, b - a + 1, c)


# ---------------------------------------------------------------- 5x7 font
def _g(*rows):
    return [int(r, 2) for r in rows]


FONT = {
    'A': _g('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
    'B': _g('11110', '10001', '10001', '11110', '10001', '10001', '11110'),
    'C': _g('01110', '10001', '10000', '10000', '10000', '10001', '01110'),
    'D': _g('11110', '10001', '10001', '10001', '10001', '10001', '11110'),
    'E': _g('11111', '10000', '10000', '11110', '10000', '10000', '11111'),
    'F': _g('11111', '10000', '10000', '11110', '10000', '10000', '10000'),
    'G': _g('01110', '10001', '10000', '10111', '10001', '10001', '01111'),
    'H': _g('10001', '10001', '10001', '11111', '10001', '10001', '10001'),
    'I': _g('01110', '00100', '00100', '00100', '00100', '00100', '01110'),
    'J': _g('00111', '00010', '00010', '00010', '00010', '10010', '01100'),
    'K': _g('10001', '10010', '10100', '11000', '10100', '10010', '10001'),
    'L': _g('10000', '10000', '10000', '10000', '10000', '10000', '11111'),
    'M': _g('10001', '11011', '10101', '10101', '10001', '10001', '10001'),
    'N': _g('10001', '11001', '10101', '10011', '10001', '10001', '10001'),
    'O': _g('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
    'P': _g('11110', '10001', '10001', '11110', '10000', '10000', '10000'),
    'Q': _g('01110', '10001', '10001', '10001', '10101', '10010', '01101'),
    'R': _g('11110', '10001', '10001', '11110', '10100', '10010', '10001'),
    'S': _g('01111', '10000', '10000', '01110', '00001', '00001', '11110'),
    'T': _g('11111', '00100', '00100', '00100', '00100', '00100', '00100'),
    'U': _g('10001', '10001', '10001', '10001', '10001', '10001', '01110'),
    'V': _g('10001', '10001', '10001', '10001', '10001', '01010', '00100'),
    'W': _g('10001', '10001', '10001', '10101', '10101', '11011', '10001'),
    'X': _g('10001', '10001', '01010', '00100', '01010', '10001', '10001'),
    'Y': _g('10001', '10001', '01010', '00100', '00100', '00100', '00100'),
    'Z': _g('11111', '00001', '00010', '00100', '01000', '10000', '11111'),
    '0': _g('01110', '10001', '10011', '10101', '11001', '10001', '01110'),
    '1': _g('00100', '01100', '00100', '00100', '00100', '00100', '01110'),
    '2': _g('01110', '10001', '00001', '00110', '01000', '10000', '11111'),
    '3': _g('11111', '00010', '00100', '00010', '00001', '10001', '01110'),
    '4': _g('00010', '00110', '01010', '10010', '11111', '00010', '00010'),
    '5': _g('11111', '10000', '11110', '00001', '00001', '10001', '01110'),
    '6': _g('00110', '01000', '10000', '11110', '10001', '10001', '01110'),
    '7': _g('11111', '00001', '00010', '00100', '01000', '01000', '01000'),
    '8': _g('01110', '10001', '10001', '01110', '10001', '10001', '01110'),
    '9': _g('01110', '10001', '10001', '01111', '00001', '00010', '01100'),
    ' ': _g('00000', '00000', '00000', '00000', '00000', '00000', '00000'),
    '.': _g('00000', '00000', '00000', '00000', '00000', '01100', '01100'),
    ',': _g('00000', '00000', '00000', '00000', '01100', '00100', '01000'),
    '-': _g('00000', '00000', '00000', '01110', '00000', '00000', '00000'),
    "'": _g('00100', '00100', '01000', '00000', '00000', '00000', '00000'),
    ':': _g('00000', '01100', '01100', '00000', '01100', '01100', '00000'),
    ';': _g('00000', '01100', '01100', '00000', '01100', '00100', '01000'),
    '!': _g('00100', '00100', '00100', '00100', '00100', '00000', '00100'),
    '?': _g('01110', '10001', '00001', '00110', '00100', '00000', '00100'),
    '(': _g('00010', '00100', '01000', '01000', '01000', '00100', '00010'),
    ')': _g('01000', '00100', '00010', '00010', '00010', '00100', '01000'),
    '/': _g('00001', '00010', '00010', '00100', '01000', '01000', '10000'),
    '%': _g('11001', '11010', '00010', '00100', '01000', '01011', '10011'),
    '+': _g('00000', '00100', '00100', '01110', '00100', '00100', '00000'),
    '=': _g('00000', '00000', '11111', '00000', '11111', '00000', '00000'),
    '&': _g('01100', '10010', '10100', '01000', '10101', '10010', '01101'),
    '"': _g('01010', '01010', '00000', '00000', '00000', '00000', '00000'),
    '*': _g('00000', '10101', '01110', '10101', '00000', '00000', '00000'),
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, c):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT['?'])
        for r in range(7):
            row = glyph[r]
            for col in range(5):
                if row >> (4 - col) & 1:
                    rect(cx + col * scale, y + r * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def wrap(text, max_w, scale):
    """Greedy word wrap; returns list of lines, each fitting max_w px."""
    words, lines, cur = text.split(' '), [], ''
    for w_ in words:
        cand = w_ if not cur else cur + ' ' + w_
        if text_w(cand, scale) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- pictograms
def pic_ship(x, y):
    # sea + warship hull + orange blast burst
    rect(x, y, 116, 116, (214, 232, 240))
    rect(x, y + 78, 116, 38, (43, 108, 178))
    for i in range(4):
        hline(x + 8 + i * 28, y + 90 + (i % 2) * 8, 18, WHITE, 3)
    tri(x + 18, y + 78, x + 98, y + 78, x + 58, y + 52, NAVY2)
    vline(x + 56, y + 30, 26, NAVY2, 4)
    rect(x + 46, y + 58, 24, 12, NAVY2)
    for k in range(8):
        ang = k * 3.14159 / 4
        line(x + 58, y + 22, int(x + 58 + 26 * (1 if k % 2 == 0 else 0.55) * math.cos(ang)),
             int(y + 22 + 26 * (1 if k % 2 == 0 else 0.55) * math.sin(ang)), ORANGE, 3)
    circle(x + 58, y + 22, 9, GOLD)


def pic_phone(x, y):
    # forged call record: document + red X
    rect(x, y, 116, 116, (238, 228, 210))
    rect(x + 26, y + 14, 64, 88, WHITE)
    rect(x + 26, y + 14, 64, 10, RED)
    for i in range(5):
        hline(x + 34, y + 32 + i * 12, 48 - (i % 2) * 12, GREY, 3)
    line(x + 22, y + 18, x + 96, y + 98, RED, 6)
    line(x + 96, y + 18, x + 22, y + 98, RED, 6)


def pic_atom(x, y):
    # nuclear centre: atom over flame
    rect(x, y, 116, 116, (226, 234, 226))
    ellipse(x + 58, y + 52, 40, 16, TEAL)
    ellipse(x + 58, y + 52, 16, 40, TEAL)
    ellipse(x + 58, y + 52, 34, 30, TEAL)
    circle(x + 58, y + 52, 10, RED)
    tri(x + 38, y + 108, x + 78, y + 108, x + 58, y + 82, ORANGE)
    tri(x + 48, y + 108, x + 68, y + 108, x + 58, y + 92, GOLD)


def pic_flag(x, y):
    # Venezuela tricolour + returning plane
    rect(x, y, 116, 116, (222, 236, 244))
    vline(x + 18, y + 12, 92, NAVY2, 4)
    rect(x + 22, y + 14, 74, 18, (252, 209, 22))
    rect(x + 22, y + 32, 74, 18, BLUE)
    rect(x + 22, y + 50, 74, 18, RED)
    tri(x + 30, y + 88, x + 86, y + 88, x + 58, y + 76, NAVY2)
    rect(x + 52, y + 78, 12, 14, NAVY2)
    line(x + 40, y + 84, x + 76, y + 84, WHITE, 2)


def pic_volcano(x, y):
    rect(x, y, 116, 116, (232, 226, 220))
    circle(x + 58, y + 22, 12, GREY)
    circle(x + 40, y + 30, 10, GREY)
    circle(x + 76, y + 30, 10, GREY)
    tri(x + 14, y + 104, x + 102, y + 104, x + 58, y + 34, BROWN)
    tri(x + 48, y + 52, x + 68, y + 52, x + 58, y + 34, ORANGE)
    line(x + 58, y + 52, x + 50, y + 88, ORANGE, 4)
    line(x + 58, y + 52, x + 66, y + 92, ORANGE, 4)


def pic_houses(x, y):
    # homes under attack in Papua
    rect(x, y, 116, 116, (240, 228, 214))
    rect(x + 12, y + 62, 40, 42, (158, 96, 58))
    tri(x + 8, y + 64, x + 56, y + 64, x + 32, y + 40, RED)
    rect(x + 64, y + 70, 36, 34, (120, 110, 96))
    tri(x + 60, y + 72, x + 104, y + 72, x + 82, y + 50, NAVY2)
    tri(x + 78, y + 12, x + 106, y + 52, x + 50, y + 52, GOLD)
    draw_text(x + 75, y + 26, '!', 2, NAVY)


# ---------------------------------------------------------------- stories
STORIES = [
    ("HOUTHI STRIKE ON SAUDI NAVAL BASE",
     "4 SYRIAN OFFICERS KILLED, 7 WOUNDED", pic_ship, RED, "MIDDLE EAST"),
    ("KREMLIN FAKES CALL, KYIV HIT",
     "UK, FRANCE DENOUNCE FORGERY; 8 KILLED IN KYIV STRIKES", pic_phone, RED, "UKRAINE WAR"),
    ("FIRE AT RUSSIA'S SAROV NUCLEAR CENTRE",
     "5 WORKERS DEAD; RADIATION SAID NORMAL", pic_atom, ORANGE, "RUSSIA"),
    ("GONZALEZ RETURNS TO VENEZUELA",
     "OPPOSITION LEADER BACK AFTER 2 YEARS IN EXILE", pic_flag, BLUE, "VENEZUELA"),
    ("SHIVELUCH VOLCANO ERUPTS",
     "ASH COLUMN RISES 10 KM OVER KAMCHATKA", pic_volcano, BROWN, "RUSSIA / NATURE"),
    ("UNREST IN INDONESIA'S PAPUA",
     "62-64 KILLED, THOUSANDS DISPLACED", pic_houses, TEAL, "INDONESIA"),
]


def draw():
    # header
    rect(0, 0, W, 152, NAVY)
    rect(0, 152, W, 5, GOLD)
    # globe pictogram
    circle(84, 76, 46, TEAL)
    ellipse(84, 76, 46, 18, (120, 200, 190))
    ellipse(84, 76, 18, 46, (120, 200, 190))
    hline(40, 76, 88, (120, 200, 190), 3)
    draw_text(158, 26, "WORLD NEWS", 7, WHITE)
    draw_text(160, 96, "FRIDAY, 4 DECEMBER 2026", 4, GOLD)

    # story grid: 2 cols x 3 rows
    cw, ch, gx, gy = 480, 226, 24, 172
    for i, (head, sub, pic, accent, tag) in enumerate(STORIES):
        cx = gx + (i % 2) * (cw + 16)
        cy = gy + (i // 2) * (ch + 14)
        rect(cx, cy, cw, ch, CELL)
        hline(cx, cy, cw, NAVY, 1)
        hline(cx, cy + ch - 1, cw, NAVY, 1)
        vline(cx, cy, ch, NAVY, 1)
        vline(cx + cw - 1, cy, ch, NAVY, 1)
        rect(cx, cy, cw, 6, accent)
        pic(cx + 16, cy + 34)
        tx = cx + 146
        tw = cw - 146 - 16
        lines = wrap(head, tw, 3)
        ly = cy + 36
        for ln in lines:
            draw_text(tx, ly, ln, 3, INK)
            ly += 26
        ly += 6
        for ln in wrap(sub, tw, 2):
            draw_text(tx, ly, ln, 2, GREY)
            ly += 19
        hline(cx + 16, cy + ch - 34, cw - 32, LIGHT, 2)
        draw_text(cx + 16, cy + ch - 26, tag, 2, accent)

    # footer strip
    fy = 890
    rect(0, fy, W, H - fy, NAVY)
    rect(0, fy, W, 4, GOLD)
    draw_text(24, fy + 16, "ALSO IN THE NEWS", 3, GOLD)
    draw_text(24, fy + 48, "US JOBS FALL 6,000 IN NOVEMBER", 2, WHITE)
    draw_text(24, fy + 72, "INDIA RAISES RATES TO 6% - MYANMAR AIRSTRIKE KILLS 23 CIVILIANS", 2, WHITE)
    draw_text(24, fy + 96, "SOURCES: AP - SCMP - THE HINDU - JUST SECURITY - THE STANDARD", 2, (150, 160, 175))


# ---------------------------------------------------------------- PNG writer
def chunk(typ, data):
    c = struct.pack('>I', len(data)) + typ + data
    return c + struct.pack('>I', zlib.crc32(typ + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(data)
    return len(data)


def main():
    draw()
    out = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'entry.png')
    n = write_png(path)
    print(f"wrote {path}: {n} bytes, {W}x{H}")


if __name__ == '__main__':
    main()
