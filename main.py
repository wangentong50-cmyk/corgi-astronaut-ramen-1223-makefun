"""A cheerful corgi astronaut slurping ramen in zero gravity.

Pure-stdlib cartoon renderer: paints one 960x960 PNG to /output/entry.png.
Scene: starfield, a round window over Earth, a corgi in a white spacesuit
with a glass helmet, a floating ramen bowl, noodles escaping upward and
chopsticks chasing them.
"""
import math
import os
import struct
import zlib

W = H = 960
px = bytearray(W * H * 3)


def put(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(rgb)


def blend(x, y, rgb, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + rgb[k] * a)


def rect(x0, y0, x1, y1, rgb):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            put(x, y, rgb)


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1.0:
                if alpha >= 1.0:
                    put(x, y, rgb)
                else:
                    blend(x, y, rgb, alpha)


def ring(cx, cy, r, width, rgb):
    for y in range(int(cy - r - width), int(cy + r + width) + 1):
        for x in range(int(cx - r - width), int(cx + r + width) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - width <= d <= r + width:
                put(x, y, rgb)


def thick_line(x0, y0, x1, y1, width, rgb):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
    for s in range(steps + 1):
        t = s / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width, width, rgb)


def wavy(x0, y0, x1, y1, amp, waves, width, rgb):
    steps = 220
    for s in range(steps + 1):
        t = s / steps
        x = x0 + (x1 - x0) * t + math.sin(t * waves * 2 * math.pi) * amp
        y = y0 + (y1 - y0) * t
        ellipse(x, y, width, width, rgb)


# --- background: deep space with a soft vignette glow ---
for y in range(H):
    for x in range(W):
        d = math.hypot(x - 480, y - 430) / 720
        put(x, y, (max(6, int(38 - 30 * d)), max(8, int(30 - 20 * d)), max(26, int(84 - 52 * d))))
seed = 1234567
for _ in range(260):
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    sx, sy = seed % W, (seed // 977) % H
    r = 1 + seed % 3
    ellipse(sx, sy, r, r, (255, 248, 220) if seed % 4 else (190, 220, 255))

# --- round window over Earth (upper right) ---
ellipse(720, 250, 215, 215, (18, 60, 130))
ellipse(660, 320, 150, 110, (36, 120, 200))
ellipse(790, 180, 120, 80, (52, 150, 220))
for cx, cy, rx, ry in [(640, 210, 70, 34), (800, 300, 84, 40), (720, 140, 52, 24), (610, 330, 58, 26)]:
    ellipse(cx, cy, rx, ry, (90, 185, 110))          # continents
for cx, cy, rx, ry in [(690, 260, 90, 22), (780, 200, 70, 18), (640, 150, 60, 16)]:
    ellipse(cx, cy, rx, ry, (240, 248, 255), 0.85)   # clouds
ring(720, 250, 218, 16, (168, 178, 196))
ring(720, 250, 236, 5, (110, 120, 140))
for ang in range(0, 360, 30):
    bx = 720 + 218 * math.cos(math.radians(ang))
    by = 250 + 218 * math.sin(math.radians(ang))
    ellipse(bx, by, 7, 7, (90, 100, 120))

# --- corgi body in a white spacesuit (floating, tilted) ---
ellipse(400, 640, 185, 150, (238, 240, 246))         # suit torso
ellipse(400, 690, 150, 105, (214, 220, 232))         # suit shading
rect(330, 560, 470, 660, (250, 250, 252))            # chest pack
rect(348, 580, 392, 612, (220, 70, 70))
rect(408, 580, 452, 612, (70, 140, 220))
ellipse(370, 636, 12, 12, (90, 200, 120))
ellipse(430, 636, 12, 12, (250, 190, 60))
thick_line(255, 600, 150, 500, 42, (238, 240, 246))  # left arm reaching up
ellipse(140, 492, 40, 40, (250, 250, 252))           # glove
thick_line(545, 610, 660, 540, 42, (238, 240, 246))  # right arm to bowl
ellipse(672, 534, 40, 40, (250, 250, 252))
thick_line(320, 770, 250, 860, 46, (238, 240, 246))  # legs kicked out
thick_line(480, 770, 570, 850, 46, (238, 240, 246))
ellipse(238, 868, 52, 34, (220, 90, 70))             # boots
ellipse(584, 858, 52, 34, (220, 90, 70))
ellipse(215, 640, 60, 44, (232, 150, 80))            # corgi tail nub peeking out

# --- corgi head inside the helmet ---
ellipse(400, 400, 150, 132, (232, 150, 80))          # head
ellipse(400, 452, 96, 72, (252, 240, 224))           # muzzle patch
# ears
for ex, flip in [(292, -1), (508, 1)]:
    for s in range(90):
        t = s / 90
        ellipse(ex + flip * 34 * t, 330 - 118 * t, 44 - 30 * t, 30 - 16 * t, (222, 132, 66))
        ellipse(ex + flip * 30 * t, 332 - 104 * t, 24 - 16 * t, 16 - 9 * t, (250, 196, 170))
ellipse(400, 340, 62, 52, (252, 240, 224))           # forehead blaze
ellipse(338, 404, 17, 22, (40, 28, 24))              # happy eyes
ellipse(462, 404, 17, 22, (40, 28, 24))
ellipse(344, 396, 6, 8, (255, 255, 255))
ellipse(468, 396, 6, 8, (255, 255, 255))
ellipse(400, 448, 26, 18, (52, 36, 34))              # nose
ellipse(400, 492, 44, 30, (150, 70, 66))             # open slurping mouth
ellipse(400, 506, 30, 16, (240, 130, 140))           # tongue
ellipse(306, 452, 26, 16, (248, 170, 150), 0.8)      # blush
ellipse(494, 452, 26, 16, (248, 170, 150), 0.8)
ring(400, 400, 196, 10, (200, 216, 236))             # helmet rim
ellipse(400, 400, 192, 192, (190, 225, 255), 0.10)   # glass tint
thick_line(268, 268, 340, 214, 9, (255, 255, 255))   # glass highlight

# --- floating ramen bowl, noodles escaping in zero gravity ---
ellipse(700, 470, 118, 40, (198, 52, 52))            # bowl rim
for s in range(70):
    t = s / 70
    ellipse(700, 478 + 62 * t, 112 - 62 * t, 20, (172, 40, 44))
ellipse(700, 462, 104, 30, (250, 196, 92))           # broth
for cx, cy in [(652, 452), (700, 442), (748, 454), (676, 466), (726, 466)]:
    ellipse(cx, cy, 22, 11, (252, 222, 140))         # noodle swirls
ellipse(742, 446, 20, 15, (255, 252, 240))           # egg
ellipse(742, 446, 9, 7, (250, 170, 50))
ellipse(648, 458, 16, 12, (120, 190, 110))           # greens
# noodles drifting up toward the corgi's mouth
wavy(660, 440, 470, 500, 20, 3, 6, (252, 222, 140))
wavy(690, 436, 440, 496, 24, 3, 6, (250, 210, 118))
wavy(640, 446, 500, 512, 16, 4, 5, (252, 230, 160))
wavy(730, 430, 790, 330, 18, 3, 5, (252, 222, 140))  # one strand escaping upward
ellipse(796, 318, 12, 9, (250, 196, 92))             # broth droplet
ellipse(820, 380, 8, 6, (250, 196, 92))
ellipse(600, 360, 9, 7, (250, 196, 92))
# chopsticks from the right glove to the bowl
thick_line(676, 520, 640, 428, 7, (140, 92, 52))
thick_line(700, 526, 686, 424, 7, (120, 78, 44))
# steam curls
wavy(660, 420, 640, 350, 12, 2, 4, (235, 244, 255))
wavy(720, 416, 736, 344, 12, 2, 4, (235, 244, 255))


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    assert size > 10000, size
    assert W == H == 960
    print(f"wrote /output/entry.png ({size} bytes)")
