#!/usr/bin/env python3
"""Original cartoon: a corgi astronaut slurping ramen in zero gravity.

Pure standard library. I render into an RGB pixel buffer with my own
ellipse / thick-line / polygon helpers, then encode a PNG by hand
(zlib for IDAT, struct + binascii.crc32 for the chunks).
"""

import binascii
import math
import os
import struct
import sys
import zlib

W = H = 960
buf = bytearray(W * H * 3)


def px(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i:i + 3] = bytes(color)
        else:
            for c in range(3):
                buf[i + c] = int(buf[i + c] * (1 - alpha) + color[c] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            px(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                px(x, y, color, alpha)


def ring(cx, cy, rx, ry, width, color, alpha=1.0):
    for y in range(int(cy - ry - width), int(cy + ry + width) + 1):
        for x in range(int(cx - rx - width), int(cx + rx + width) + 1):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= width / 2:
                px(x, y, color, alpha)


def disc(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def line(x0, y0, x1, y1, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for s in range(steps + 1):
        t = s / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, alpha)


def poly(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        for x in range(max(0, int(min(xs))), min(W, int(max(xs)) + 1)):
            inside = False
            j = len(points) - 1
            for i in range(len(points)):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                px(x, y, color, alpha)


def poly_outline(points, width, color, alpha=1.0):
    for i in range(len(points)):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % len(points)]
        line(x0, y0, x1, y1, width, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        disc(cx, cy, r, color, alpha)


def wavy(x0, y0, x1, y1, amp, waves, width, color, phase=0.0):
    """A noodle strand: a sine wave stretched between two points."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length, dx / length
    prev = None
    for s in range(121):
        t = s / 120
        off = math.sin(t * waves * 2 * math.pi + phase) * amp * math.sin(t * math.pi)
        point = (x0 + dx * t + nx * off, y0 + dy * t + ny * off)
        if prev:
            line(prev[0], prev[1], point[0], point[1], width, color)
        prev = point


def loop_noodle(cx, cy, r, width, color, start=0.0, sweep=5.2):
    prev = None
    for s in range(91):
        a = start + sweep * s / 90
        rr = r * (0.72 + 0.28 * math.sin(a * 2.3))
        point = (cx + rr * math.cos(a), cy + rr * 0.78 * math.sin(a))
        if prev:
            line(prev[0], prev[1], point[0], point[1], width, color)
        prev = point


# Palette
NAVY = (16, 24, 58)
WALL = (38, 74, 92)
WALL_D = (27, 55, 72)
STEEL = (150, 168, 182)
STEEL_D = (92, 110, 126)
INK = (43, 36, 48)
WHITE = (250, 250, 246)
SUIT_SH = (203, 216, 228)
TAN = (232, 158, 74)
TAN_D = (196, 116, 48)
CREAM = (255, 238, 205)
PINK = (244, 139, 154)
RED = (216, 64, 64)
NOODLE = (250, 205, 92)
NOODLE_D = (232, 168, 58)
EARTH = (52, 128, 214)
LAND = (74, 178, 110)
GOLD = (250, 190, 70)


def draw_background():
    for y in range(H):
        t = y / H
        rect(0, y, W, y + 1, (int(44 - 14 * t), int(86 - 22 * t), int(104 - 24 * t)))
    # cabin wall panels
    for x in (60, 300, 900):
        line(x, 0, x, H, 5, WALL_D)
    line(0, 845, W, 845, 6, WALL_D)
    for cx, cy in ((60, 70), (60, 790), (900, 70), (900, 790), (300, 70)):
        disc(cx, cy, 9, STEEL_D)
        disc(cx - 3, cy - 3, 3, STEEL)
    # blinking cabin lights
    for i, color in enumerate((RED, GOLD, LAND)):
        disc(96 + i * 46, 118, 13, color)
        ring(96 + i * 46, 118, 17, 17, 4, STEEL_D)


def draw_window():
    cx, cy, r = 672, 318, 252
    disc(cx, cy, r + 34, STEEL_D)
    disc(cx, cy, r + 20, STEEL)
    disc(cx, cy, r, NAVY)
    # stars inside the window
    seed = 7
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        a = (seed % 628) / 100
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        d = (seed % 1000) / 1000 * (r - 18)
        x, y = cx + d * math.cos(a), cy + d * math.sin(a)
        disc(x, y, 2.6 if seed % 5 else 4, WHITE)
    # Earth, low in the window, clipped by re-drawing the rim afterwards
    ex, ey, er = cx - 30, cy + 205, 265
    for y in range(int(ey - er), int(ey + er) + 1):
        for x in range(int(ex - er), int(ex + er) + 1):
            if (x - ex) ** 2 + (y - ey) ** 2 <= er ** 2 and (x - cx) ** 2 + (y - cy) ** 2 <= r ** 2:
                shade = 0.75 + 0.25 * max(0.0, 1 - math.hypot(x - ex + 90, y - ey + 90) / er)
                px(x, y, tuple(int(c * shade) for c in EARTH))
    for bx, by, brx, bry in ((560, 430, 78, 40), (700, 470, 96, 48), (640, 392, 52, 28), (790, 420, 44, 30)):
        # continents, only where they sit on the planet and inside the glass
        for y in range(by - bry, by + bry + 1):
            for x in range(bx - brx, bx + brx + 1):
                if ((x - bx) / brx) ** 2 + ((y - by) / bry) ** 2 <= 1 \
                        and (x - ex) ** 2 + (y - ey) ** 2 <= (er - 6) ** 2 \
                        and (x - cx) ** 2 + (y - cy) ** 2 <= r ** 2:
                    px(x, y, LAND)
    for bx, by, brx in ((585, 405, 62), (735, 438, 78), (655, 500, 90)):
        for y in range(by - 16, by + 17):
            for x in range(bx - brx, bx + brx + 1):
                if ((x - bx) / brx) ** 2 + ((y - by) / 16) ** 2 <= 1 \
                        and (x - ex) ** 2 + (y - ey) ** 2 <= er ** 2 \
                        and (x - cx) ** 2 + (y - cy) ** 2 <= r ** 2:
                    px(x, y, WHITE, 0.85)
    ring(cx, cy, r + 20, r + 20, 10, STEEL_D)
    ring(cx, cy, r, r, 7, (210, 226, 238))
    for i in range(12):
        a = i * math.pi / 6
        disc(cx + (r + 27) * math.cos(a), cy + (r + 27) * math.sin(a), 7, STEEL_D)
    # glass glare
    line(cx - 150, cy - 170, cx - 40, cy - 60, 26, WHITE, 0.16)
    line(cx - 105, cy - 185, cx - 25, cy - 105, 12, WHITE, 0.16)


def draw_corgi():
    # backpack peeking out behind the suit
    rounded_rect(150, 452, 268, 682, 42, RED)
    rounded_rect(172, 486, 246, 560, 24, (240, 120, 96))
    disc(209, 612, 20, GOLD)
    ring(209, 612, 20, 20, 5, INK)
    # stubby floating legs + boots
    line(330, 700, 268, 792, 62, WHITE)
    line(330, 700, 268, 792, 62, WHITE)
    ellipse(252, 806, 58, 34, RED)
    ellipse(252, 796, 58, 26, (238, 96, 88))
    line(478, 706, 552, 786, 62, WHITE)
    ellipse(572, 798, 58, 34, RED)
    ellipse(572, 788, 58, 26, (238, 96, 88))
    # tail nub
    disc(238, 668, 34, CREAM)
    ring(238, 668, 34, 34, 5, TAN_D)
    # suit body
    ellipse(408, 596, 168, 148, WHITE)
    ellipse(408, 596, 168, 148, WHITE)
    ring(408, 596, 168, 148, 7, STEEL_D)
    ellipse(408, 650, 118, 88, SUIT_SH, 0.55)
    # belt + chest control pack
    line(272, 668, 544, 668, 26, STEEL_D)
    rounded_rect(372, 690, 444, 736, 12, GOLD)
    ring(408, 713, 18, 13, 5, INK)
    rounded_rect(330, 522, 486, 618, 22, (226, 236, 244))
    poly_outline([(330, 544), (352, 522), (464, 522), (486, 544),
                  (486, 596), (464, 618), (352, 618), (330, 596)], 5, STEEL_D)
    for i, color in enumerate((RED, GOLD, LAND, EARTH)):
        disc(362 + i * 32, 556, 11, color)
        ring(362 + i * 32, 556, 11, 11, 3, INK)
    rect(352, 584, 464, 600, NAVY)
    for i in range(5):
        rect(360 + i * 21, 588, 372 + i * 21, 596, (120, 230, 190))
    # mission patch: a tiny planet
    disc(516, 540, 30, EARTH)
    ellipse(504, 530, 16, 10, LAND)
    ring(516, 540, 30, 30, 5, GOLD)

    # left arm waving
    line(292, 540, 176, 442, 58, WHITE)
    line(292, 540, 176, 442, 58, WHITE)
    disc(164, 428, 40, WHITE)
    ring(164, 428, 40, 40, 6, STEEL_D)
    for dx, dy in ((-26, -34), (0, -44), (27, -32)):
        line(164, 420, 164 + dx, 420 + dy, 17, WHITE)
        disc(164 + dx, 420 + dy, 12, TAN)
    disc(164, 428, 17, TAN)

    # right arm reaching to the ramen cup
    line(520, 566, 636, 640, 58, WHITE)
    disc(648, 648, 38, WHITE)
    ring(648, 648, 38, 38, 6, STEEL_D)

    # ears (behind the helmet glass, in front of the wall)
    for tip, base_l, base_r in (((272, 176), (300, 300), (368, 262)),
                                ((528, 176), (432, 262), (500, 300))):
        poly([tip, base_l, base_r], TAN)
        poly_outline([tip, base_l, base_r], 7, TAN_D)
        inner = [(tip[0], tip[1] + 52),
                 ((base_l[0] + tip[0]) / 2 + 8, (base_l[1] + tip[1]) / 2 + 26),
                 ((base_r[0] + tip[0]) / 2 - 8, (base_r[1] + tip[1]) / 2 + 26)]
        poly(inner, PINK)

    # head
    ellipse(400, 352, 138, 122, TAN)
    ring(400, 352, 138, 122, 6, TAN_D)
    ellipse(400, 300, 52, 74, CREAM)          # white forehead blaze
    ellipse(400, 420, 86, 58, CREAM)          # muzzle
    ellipse(400, 398, 30, 21, INK)            # nose
    disc(390, 390, 8, WHITE)
    # open happy mouth with tongue, mid-slurp
    ellipse(400, 452, 42, 30, (122, 52, 58))
    ellipse(400, 466, 27, 17, PINK)
    line(400, 452, 400, 478, 5, (214, 96, 116))
    # joyful closed-ish eyes with highlights
    for ex in (332, 468):
        ellipse(ex, 352, 17, 23, INK)
        disc(ex + 6, 343, 6, WHITE)
        line(ex - 24, 318, ex + 20, 308, 8, TAN_D)   # brow
    ellipse(306, 408, 27, 16, PINK, 0.75)     # blush
    ellipse(494, 408, 27, 16, PINK, 0.75)
    for sx in (-1, 1):                        # whisker dots
        for i in range(3):
            disc(400 + sx * (44 + i * 17), 424 + (i % 2) * 10, 3, TAN_D)

    # helmet: glass dome + collar ring over everything
    disc(400, 348, 196, (190, 225, 245), 0.14)
    ring(400, 348, 196, 196, 13, STEEL)
    ring(400, 348, 196, 196, 5, STEEL_D)
    line(268, 218, 348, 148, 24, WHITE, 0.35)
    line(300, 252, 372, 182, 11, WHITE, 0.35)
    ellipse(400, 528, 128, 34, STEEL)
    ellipse(400, 520, 128, 30, (196, 210, 222))
    ring(400, 524, 128, 32, 6, STEEL_D)
    disc(292, 524, 13, RED)
    disc(508, 524, 13, GOLD)


def draw_ramen():
    # cup held low-right of the corgi
    cup = [(612, 646), (796, 646), (762, 812), (646, 812)]
    poly(cup, WHITE)
    poly([(612, 646), (796, 646), (788, 706), (620, 706)], RED)
    poly_outline(cup, 7, INK)
    ellipse(704, 646, 92, 24, (255, 224, 150))
    ring(704, 646, 92, 24, 6, INK)
    ellipse(704, 646, 74, 16, (246, 178, 84))     # broth
    for i in range(4):                             # noodle swirls in the broth
        loop_noodle(660 + i * 30, 644, 15, 6, NOODLE, start=i * 1.3, sweep=4.6)
    disc(748, 640, 13, LAND)                       # spring onion / egg bits
    disc(664, 652, 11, WHITE)
    disc(664, 652, 6, GOLD)
    # label on the cup: a little paw
    disc(704, 756, 24, RED)
    for dx, dy in ((-30, -22), (-10, -32), (12, -32), (31, -21)):
        ellipse(704 + dx, 756 + dy, 10, 13, RED)
    # chopsticks from the paw up to the mouth, lifting noodles
    line(648, 640, 470, 430, 11, (146, 92, 48))
    line(664, 656, 492, 452, 11, (170, 110, 58))
    disc(648, 648, 30, TAN)                        # paw gripping the sticks
    ring(648, 648, 30, 30, 5, TAN_D)
    for i in range(3):
        line(632 + i * 16, 632, 632 + i * 16, 652, 5, TAN_D)
    # the great slurp: strands from cup to mouth
    wavy(690, 640, 428, 462, 26, 3.2, 9, NOODLE)
    wavy(716, 638, 446, 470, 30, 3.8, 8, NOODLE_D, phase=1.4)
    wavy(664, 642, 414, 458, 22, 2.8, 7, NOODLE, phase=2.6)
    # escaped noodles drifting in zero gravity
    loop_noodle(856, 640, 46, 9, NOODLE, start=0.4)
    loop_noodle(140, 640, 40, 9, NOODLE_D, start=2.0)
    loop_noodle(596, 208, 34, 8, NOODLE, start=1.1)
    loop_noodle(884, 838, 38, 8, NOODLE, start=3.0)
    wavy(820, 760, 900, 700, 16, 2.4, 7, NOODLE_D)
    wavy(96, 300, 168, 372, 15, 2.2, 7, NOODLE)
    # broth droplets + veg bits floating free
    for x, y, r, color in ((824, 560, 12, GOLD), (104, 540, 10, GOLD),
                           (560, 128, 11, GOLD), (872, 452, 9, LAND),
                           (210, 150, 10, LAND), (788, 858, 11, GOLD),
                           (120, 850, 12, GOLD), (640, 880, 9, LAND)):
        disc(x, y, r, color)
        disc(x - r // 3, y - r // 3, max(2, r // 3), WHITE)
    # sparkles
    for x, y, s in ((150, 220, 22), (880, 150, 18), (540, 860, 20), (92, 730, 16)):
        line(x - s, y, x + s, y, 6, GOLD)
        line(x, y - s, x, y + s, 6, GOLD)
        disc(x, y, 6, WHITE)


def encode_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def validate_png(path):
    """Re-read the file and assert it is a real 960x960 PNG with content."""
    with open(path, "rb") as fh:
        data = fh.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "missing PNG signature"
    assert data[12:16] == b"IHDR", "first chunk is not IHDR"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (960, 960), f"expected 960x960, got {width}x{height}"
    assert len(data) > 20000, f"PNG suspiciously small ({len(data)} bytes); scene may be blank"
    assert data[-8:-4] == b"IEND", "missing IEND chunk"


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    draw_background()
    draw_window()
    draw_corgi()
    draw_ramen()
    size = encode_png(out)
    validate_png(out)
    print(f"wrote {out} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
