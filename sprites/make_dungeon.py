"""Torch-lit pixel-art dungeon arena (top-down, 3/4 props).

Drawn at 256x160 art pixels, scaled x6 to 1536x960 (same as the sketch).
Outputs: dungeon_map.png (lit), dungeon_map_unlit.png, dungeon_map_1x.png,
dungeon_flicker.gif, dungeon_walkable_mask.png (white = floor).
"""
import math
import random
import sys
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
W, H, S = 256, 160, 6
rnd = random.Random(13)


# ------------------------------------------------------------ helpers
def clamp(v, a=0, b=255):
    return max(a, min(b, int(v)))


def mix(c1, c2, t):
    return tuple(clamp(a + (b - a) * t) for a, b in zip(c1, c2))


def shade(c, f):
    return tuple(clamp(v * f) for v in c)


def value_noise(seed, cell):
    r = random.Random(seed)
    gw, gh = (W * 3) // cell + 3, (H * 3) // cell + 3
    g = [[r.random() for _ in range(gw)] for _ in range(gh)]

    def f(x, y):
        gx, gy = x / cell, y / cell
        x0, y0 = int(gx), int(gy)
        tx, ty = gx - x0, gy - y0
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = g[y0][x0] + (g[y0][x0 + 1] - g[y0][x0]) * tx
        b = g[y0 + 1][x0] + (g[y0 + 1][x0 + 1] - g[y0 + 1][x0]) * tx
        return a + (b - a) * ty
    return f


N1, N2 = value_noise(1, 9), value_noise(2, 4)
px = [[(0, 0, 0)] * W for _ in range(H)]


def put(x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < W and 0 <= y < H:
        px[y][x] = c


def blend(x, y, c, a):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < W and 0 <= y < H:
        px[y][x] = mix(px[y][x], c, a)


def get(x, y):
    return px[y][x]


def rect(x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(x, y, c)


def disc(cx, cy, r, c, a=None):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                (put(x, y, c) if a is None else blend(x, y, c, a))


def line(x0, y0, x1, y1, c, a=None):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        t = i / max(n, 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        (put(x, y, c) if a is None else blend(x, y, c, a))


OUTL = (10, 8, 12)

# ------------------------------------------------------------ layout
BLOCKS = {"TOP": (0, 0, 255, 14)}             # back wall along the top of the room


def in_block(x, y):
    for (x0, y0, x1, y1) in BLOCKS.values():
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


def is_floor_raw(x, y):
    if in_block(x, y):
        return False
    if x <= 8 + int(2 * math.sin(y * 0.4)) or x >= 247 - int(2 * math.sin(y * 0.33 + 1)):
        return False
    if y >= 149 - int(2 * math.sin(x * 0.3)):
        return False
    return True


FLOOR = [[is_floor_raw(x, y) for x in range(W)] for y in range(H)]

# ------------------------------------------------------------ 1. cave rock everywhere
ROCK = [(46, 42, 44), (56, 51, 52), (38, 34, 37), (64, 58, 58)]
for y in range(H):
    for x in range(W):
        n = N1(x, y) * 0.7 + N2(x, y) * 0.3
        c = mix((30, 27, 30), (78, 72, 70), n)
        if rnd.random() < 0.05:
            c = shade(c, 0.85)
        px[y][x] = c

# ------------------------------------------------------------ 2. flagstone floor
TW, TH = 14, 10
tile_tone = {}
for y in range(H):
    for x in range(W):
        if not FLOOR[y][x]:
            continue
        row = y // TH
        ox = (row % 2) * (TW // 2)
        tx, ty = (x + ox) // TW, row
        key = (tx, ty)
        if key not in tile_tone:
            tile_tone[key] = rnd.uniform(0.82, 1.08)
        lx, ly = (x + ox) % TW, y % TH
        base = mix((100, 94, 88), (128, 120, 110), N2(x * 1.5, y * 1.5))
        c = shade(base, tile_tone[key])
        if lx == 0 or ly == 0:
            c = (58, 54, 52)                                # mortar
        elif lx == 1 or ly == 1:
            c = shade(c, 1.08)                              # chipped highlight edge
        elif lx == TW - 1 or ly == TH - 1:
            c = shade(c, 0.86)
        px[y][x] = c
# cracks on a few tiles
for _ in range(26):
    x, y = rnd.randint(22, 240), rnd.randint(2, 116)
    if not FLOOR[y][x]:
        continue
    for _ in range(rnd.randint(3, 7)):
        if 0 <= x < W and 0 <= y < H and FLOOR[y][x]:
            px[y][x] = shade(px[y][x], 0.6)
        x += rnd.choice([-1, 0, 1]); y += rnd.choice([0, 1])
# darken floor next to walls (ambient occlusion)
for y in range(H):
    for x in range(W):
        if FLOOR[y][x]:
            d = 9
            for r in range(1, 5):
                if any(not FLOOR[min(max(y + dy, 0), H - 1)][min(max(x + dx, 0), W - 1)]
                       for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r))):
                    d = r
                    break
            if d < 5:
                px[y][x] = shade(px[y][x], 0.62 + 0.09 * d)

# ------------------------------------------------------------ 3. masonry wall blocks
CAP, CAP_L, CAP_D = (104, 98, 96), (130, 124, 118), (70, 64, 64)
BRICK = [(70, 62, 64), (78, 70, 70), (62, 56, 58)]
FACE_ROWS = 7


def masonry(x0, y0, x1, y1, bw=8, bh=4, palette=BRICK, mortar=(36, 32, 34), seed=0):
    r = random.Random(seed)
    tone = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            row = (y - y0) // bh
            ox = (row % 2) * (bw // 2)
            k = ((x - x0 + ox) // bw, row)
            if k not in tone:
                tone[k] = r.choice(palette)
            lx, ly = (x - x0 + ox) % bw, (y - y0) % bh
            c = tone[k]
            if lx == 0 or ly == bh - 1:
                c = mortar
            elif ly == 0:
                c = shade(c, 1.12)
            put(x, y, c)


for name, (x0, y0, x1, y1) in BLOCKS.items():
    for y in range(y0, y1 + 1):                             # rough, dark rock-hewn top
        for x in range(x0, x1 + 1):
            n = N1(x * 1.3 + 40, y * 1.3) * 0.6 + N2(x, y) * 0.4
            px[y][x] = mix((24, 22, 26), (52, 48, 50), n)
            if N1(x * 2, y * 2) > 0.74:
                blend(x, y, (40, 52, 36), 0.4)              # moss
    # cut-stone cap along every edge that meets the floor (2 px)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = None
            for r in (1, 2):
                if any(0 <= x + dx * r < W and 0 <= y + dy * r < H and FLOOR[y + dy * r][x + dx * r]
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    d = r
                    break
            if d == 1:
                put(x, y, CAP_L if (x + 2 * y) % 9 else CAP_D)
            elif d == 2:
                put(x, y, CAP if (x + 2 * y) % 9 else CAP_D)
                # a dark line where cap meets the rough top
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if get(x, y) not in (CAP, CAP_L, CAP_D):
                if any(0 <= x + dx < W and 0 <= y + dy < H and get(x + dx, y + dy) in (CAP, CAP_L, CAP_D)
                       and not FLOOR[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    put(x, y, OUTL)

# tall front faces where a block's lower edge looks down onto the arena
FACE_ROWS = 9
for name in ("TOP",):
    x0, y0, x1, y1 = BLOCKS[name]
    fy0 = y1 - FACE_ROWS + 1
    xs = [x for x in range(x0, x1 + 1) if y1 + 1 < H and FLOOR[y1 + 1][x]]
    fx0, fx1 = min(xs), max(xs)
    masonry(fx0, fy0, fx1, y1, bw=8, bh=3, palette=[(84, 76, 76), (94, 86, 84), (74, 68, 70)],
            mortar=(34, 30, 32), seed=7)
    rect(fx0, fy0 - 2, fx1, fy0 - 2, CAP_L)                  # cap ledge on top of the face
    rect(fx0, fy0 - 1, fx1, fy0 - 1, CAP_D)
    rect(fx0, fy0 - 3, fx1, fy0 - 3, OUTL)
    for x in range(fx0, fx1 + 1):                           # shadow at the wall's foot
        for k in range(1, 5):
            if y1 + k < H and FLOOR[y1 + k][x]:
                px[y1 + k][x] = shade(px[y1 + k][x], 0.5 + 0.11 * k)

# ------------------------------------------------------------ 4. boulders (the black lines)
def boulder(cx, cy, rx, ry, seed):
    r = random.Random(seed)
    pts = set()
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            wob = 1 + 0.12 * math.sin(math.atan2(y - cy, x - cx) * 3 + seed)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= wob:
                pts.add((x, y))
    for (x, y) in pts:
        nx, ny = (x - cx) / rx, (y - cy) / ry
        dot = -0.6 * nx - 0.7 * ny
        base = mix((58, 54, 56), (92, 86, 84), N2(x * 2, y * 2))
        c = shade(base, 1.25) if dot > 0.5 else (shade(base, 0.7) if dot < -0.3 else base)
        if r.random() < 0.06:
            c = shade(c, 0.8)
        put(x, y, c)
    for (x, y) in pts:                                       # dark outline
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in pts:
                put(x + dx, y + dy, OUTL)


BOULDERS = [
    (3, 20, 6, 6),
    (252, 25, 7, 6),
    (5, 33, 7, 7),
    (250, 38, 8, 7),
    (3, 46, 8, 6),
    (252, 51, 6, 6),
    (5, 59, 6, 7),
    (250, 64, 7, 7),
    (3, 72, 7, 6),
    (252, 77, 8, 6),
    (5, 85, 8, 7),
    (250, 90, 6, 7),
    (3, 98, 6, 6),
    (252, 103, 7, 6),
    (5, 111, 7, 7),
    (250, 116, 8, 7),
    (3, 124, 8, 6),
    (252, 129, 6, 6),
    (5, 137, 6, 7),
    (250, 142, 7, 7),
    (6, 155, 8, 5),
    (21, 156, 9, 6),
    (36, 155, 10, 5),
    (51, 156, 8, 6),
    (66, 155, 9, 5),
    (81, 156, 10, 6),
    (96, 155, 8, 5),
    (111, 156, 9, 6),
    (126, 155, 10, 5),
    (141, 156, 8, 6),
    (156, 155, 9, 5),
    (171, 156, 10, 6),
    (186, 155, 8, 5),
    (201, 156, 9, 6),
    (216, 155, 10, 5),
    (231, 156, 8, 6),
    (246, 155, 9, 5),
    (9, 145, 5, 4),
    (247, 145, 5, 4),
    (60, 150, 4, 3),
    (180, 150, 4, 3),
    (12, 30, 3, 3),
    (244, 96, 3, 3),
]
for i, (x, y, rx, ry) in enumerate(BOULDERS):
    boulder(x, y, rx, ry, i)
# darkness below the arena (bottom strip)
for y in range(150, H):
    for x in range(W):
        px[y][x] = shade(px[y][x], max(0.4, 1 - (y - 150) * 0.05))

# ------------------------------------------------------------ 5. iron gate at the top entrance
GX0, GX1 = 114, 142
rect(GX0 - 2, 3, GX1 + 2, 14, CAP_D)                                          # stone frame
rect(GX0, 5, GX1, 14, (10, 8, 12))                                             # black beyond
rect(GX0 + 2, 4, GX1 - 2, 4, (10, 8, 12))                                      # arched top
for x in range(GX0 + 1, GX1, 3):
    rect(x, 5, x, 14, (74, 70, 76)); put(x, 5, (116, 110, 114)); put(x, 14, (40, 36, 40))
for y in (8, 11):
    rect(GX0, y, GX1, y, (60, 56, 62))
rect(GX0 - 2, 2, GX1 + 2, 2, OUTL)
for x in (GX0 - 3, GX1 + 3):
    rect(x, 2, x, 14, OUTL)

# ------------------------------------------------------------ 6. blood
BLOOD = (92, 10, 16)
BLOOD_D = (58, 6, 12)
BLOOD_L = (128, 22, 26)


def pool(cx, cy, r, seed, a=0.85):
    rr = random.Random(seed)
    blobs = [(cx, cy, r)] + [(cx + rr.uniform(-r, r), cy + rr.uniform(-r * 0.6, r * 0.6), r * rr.uniform(0.4, 0.8)) for _ in range(4)]
    cells = set()
    for (bx, by, br) in blobs:
        for y in range(int(by - br) - 1, int(by + br) + 2):
            for x in range(int(bx - br) - 1, int(bx + br) + 2):
                if (x - bx) ** 2 + ((y - by) * 1.3) ** 2 <= br * br:
                    cells.add((x, y))
    for (x, y) in cells:
        if 0 <= x < W and 0 <= y < H and FLOOR[y][x]:
            edge = any((x + dx, y + dy) not in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            blend(x, y, BLOOD_D if edge else BLOOD, a)
    # a glossy highlight
    blend(cx - r * 0.3, cy - r * 0.3, BLOOD_L, 0.9); blend(cx - r * 0.3 + 1, cy - r * 0.3, BLOOD_L, 0.6)
    for _ in range(int(r * 2.5)):                                   # splatter drops
        ang = rr.uniform(0, 6.28); d = rr.uniform(r * 1.1, r * 2.4)
        x, y = cx + d * math.cos(ang), cy + d * math.sin(ang) * 0.8
        if 0 <= int(x) < W and 0 <= int(y) < H and FLOOR[int(y)][int(x)]:
            blend(x, y, BLOOD, 0.85)
            if rr.random() < 0.3:
                blend(x + math.cos(ang), y + math.sin(ang) * 0.8, BLOOD_D, 0.7)


pool(33, 76, 4.5, 1)          # under the rack
pool(236, 74, 3.5, 2)         # leaking from the iron maiden
pool(44, 134, 3.0, 3)         # under the spiked chair
pool(128, 80, 5.5, 4)         # around the drain
pool(206, 138, 2.6, 11)       # under the cage
pool(78, 52, 2.5, 5); pool(190, 96, 2.8, 6); pool(170, 40, 2.0, 7); pool(120, 30, 2.2, 8)
pool(62, 104, 2.0, 9); pool(214, 58, 1.8, 10); pool(150, 120, 2.4, 12); pool(96, 128, 1.8, 13)
pool(24, 112, 2.0, 14); pool(232, 118, 2.0, 15)
# drag trail with smeared hand prints: from the rack, past the drain, to the gate
trail = [(40, 72), (56, 74), (74, 76), (92, 78), (110, 80), (122, 70), (126, 54), (127, 38), (128, 22), (128, 16)]
for (a, b) in zip(trail, trail[1:]):
    n = int(math.hypot(b[0] - a[0], b[1] - a[1]))
    for i in range(n):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        fade = 0.75 - 0.5 * (trail.index(a) / len(trail))
        for w in (-1, 0, 1):
            if rnd.random() < 0.8:
                blend(x + w * 0.6, y + w, BLOOD, fade * (0.6 if w else 1))
for (hx, hy) in [(82, 77), (124, 60), (127, 30)]:                    # hand prints
    disc(hx, hy, 1.2, BLOOD_D, 0.8)
    for k in range(4):
        blend(hx - 1.5 + k, hy - 2, BLOOD_D, 0.75)

# ------------------------------------------------------------ 7. torture devices & props
WOOD, WOOD_L, WOOD_D = (98, 64, 38), (128, 86, 52), (62, 38, 22)
IRON, IRON_L, IRON_D = (70, 68, 76), (112, 108, 116), (40, 38, 44)
RUST = (120, 64, 36)
BONE, BONE_D = (214, 204, 178), (150, 140, 118)


def outline_rect(x0, y0, x1, y1):
    for x in range(x0 - 1, x1 + 2):
        put(x, y0 - 1, OUTL); put(x, y1 + 1, OUTL)
    for y in range(y0 - 1, y1 + 2):
        put(x0 - 1, y, OUTL); put(x1 + 1, y, OUTL)


def shadow(x0, y0, x1, y1, a=0.45):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            blend(x, y, (0, 0, 0), a)


def rack(x0, y0):
    shadow(x0 + 1, y0 + 9, x0 + 26, y0 + 12)
    for (a, b) in ((0, 8), (24, 8)):                                 # legs
        rect(x0 + a, y0 + 3, x0 + a + 1, y0 + b + 2, WOOD_D)
    rect(x0, y0 + 2, x0 + 25, y0 + 7, WOOD)                          # bed
    rect(x0, y0 + 2, x0 + 25, y0 + 2, WOOD_L)
    rect(x0, y0 + 7, x0 + 25, y0 + 7, WOOD_D)
    for x in range(x0 + 3, x0 + 24, 4):
        put(x, y0 + 4, WOOD_D)                                       # plank seams
    outline_rect(x0, y0 + 2, x0 + 25, y0 + 7)
    for (rx_) in (x0 - 1, x0 + 24):                                  # rollers with handles
        rect(rx_, y0, rx_ + 2, y0 + 9, WOOD_D)
        rect(rx_, y0 + 1, rx_ + 2, y0 + 1, WOOD_L)
        outline_rect(rx_, y0, rx_ + 2, y0 + 9)
        line(rx_ + 1, y0 + 4, rx_ + 1 + (4 if rx_ > x0 else -4), y0 + 1, IRON_L)
    for yy in (y0 + 3, y0 + 6):                                      # ropes stretched along the bed
        line(x0 + 2, yy, x0 + 23, yy, (176, 150, 104))
    rect(x0 + 10, y0 + 3, x0 + 14, y0 + 6, BLOOD)                    # stained middle
    put(x0 + 11, y0 + 4, BLOOD_L)


def iron_maiden(x0, y0):                                             # 11 x 20, standing
    shadow(x0 - 1, y0 + 18, x0 + 12, y0 + 21)
    shape = []
    for y in range(20):
        half = 4 + (1 if 3 <= y <= 15 else 0) - (1 if y < 2 else 0) - (1 if y > 17 else 0)
        shape.append(half)
    cx = x0 + 5
    pts = set()
    for y, half in enumerate(shape):
        for x in range(cx - half, cx + half + 1):
            pts.add((x, y0 + y))
    for (x, y) in pts:
        c = IRON if x < cx + 2 else IRON_D
        if x <= cx - 3:
            c = IRON_L
        put(x, y, c)
    for y in range(y0 + 1, y0 + 19):                                 # door seam, rivets
        put(cx, y, IRON_D)
    for (x, y) in [(cx - 3, y0 + 4), (cx + 3, y0 + 4), (cx - 3, y0 + 15), (cx + 3, y0 + 15)]:
        put(x, y, IRON_L)
    # a crude, sorrowful face cast in the lid
    put(cx - 2, y0 + 3, OUTL); put(cx + 2, y0 + 3, OUTL)
    line(cx - 1, y0 + 6, cx + 1, y0 + 6, OUTL)
    for (x, y) in [(cx - 2, y0 + 4), (cx + 2, y0 + 4)]:
        put(x, y, BLOOD)                                             # bloody tears
    for y in range(y0 + 9, y0 + 20):                                 # blood running out of the seam
        if y % 3:
            put(cx + (y % 2), y, BLOOD)
    for k in range(3):
        put(cx + 4 - k, y0 + 10 + k * 3, RUST)
    for (x, y) in pts:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in pts:
                put(x + dx, y + dy, OUTL)


def spiked_chair(x0, y0):                                            # 11 x 15, front view
    shadow(x0, y0 + 13, x0 + 11, y0 + 16)
    SP = (176, 172, 176)
    pts = set()
    def fill(x0_, y0_, x1_, y1_, c):
        for y in range(y0_, y1_ + 1):
            for x in range(x0_, x1_ + 1):
                put(x, y, c); pts.add((x, y))
    fill(x0 + 2, y0, x0 + 8, y0 + 7, IRON)                          # tall back
    fill(x0 + 3, y0 - 1, x0 + 7, y0 - 1, IRON)                      # rounded top
    fill(x0, y0 + 8, x0 + 10, y0 + 10, IRON_L)                       # seat, wider than the back
    fill(x0 + 1, y0 + 11, x0 + 9, y0 + 11, IRON_D)                   # seat front edge
    fill(x0, y0 + 11, x0 + 1, y0 + 15, IRON_D)                       # front legs
    fill(x0 + 9, y0 + 11, x0 + 10, y0 + 15, IRON_D)
    fill(x0 - 1, y0 + 5, x0 + 1, y0 + 6, IRON)                       # armrests
    fill(x0 + 9, y0 + 5, x0 + 11, y0 + 6, IRON)
    for (x, y) in list(pts):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in pts:
                put(x + dx, y + dy, OUTL)
    for y in range(y0, y0 + 8, 2):                                   # spikes on the back
        for x in range(x0 + 3 + (y // 2) % 2, x0 + 8, 2):
            put(x, y, SP)
    for x in range(x0 + 1, x0 + 10, 2):                              # spikes on the seat
        put(x, y0 + 9, SP)
    for x in (x0 - 1, x0 + 11):                                      # leather straps
        put(x, y0 + 6, (120, 74, 44))
    for (x, y) in [(x0 + 4, y0 + 9), (x0 + 6, y0 + 10), (x0 + 5, y0 + 4), (x0 + 5, y0 + 12)]:
        put(x, y, BLOOD)


def cage(x0, y0):                                                    # hanging cage with remains
    line(x0 + 5, y0 - 14, x0 + 5, y0, IRON_D)                        # chain up to the ceiling
    for y in range(y0 - 14, y0, 2):
        put(x0 + 5, y, IRON_L)
    shadow(x0, y0 + 16, x0 + 11, y0 + 18, 0.35)
    rect(x0 + 1, y0, x0 + 9, y0 + 1, IRON)                           # top
    rect(x0, y0 + 14, x0 + 10, y0 + 15, IRON)                        # bottom
    # skeleton slumped inside
    disc(x0 + 4, y0 + 6, 1.6, BONE)
    put(x0 + 3, y0 + 6, OUTL); put(x0 + 5, y0 + 6, OUTL); put(x0 + 4, y0 + 8, BONE_D)
    rect(x0 + 4, y0 + 9, x0 + 4, y0 + 12, BONE)
    for y in (y0 + 10, y0 + 12):
        line(x0 + 2, y, x0 + 6, y, BONE_D)
    line(x0 + 4, y0 + 9, x0 + 8, y0 + 13, BONE)                      # dangling arm
    line(x0 + 3, y0 + 13, x0 + 7, y0 + 13, BONE)
    for x in range(x0, x0 + 11, 2):                                  # bars over everything
        rect(x, y0 + 1, x, y0 + 14, IRON_D)
        put(x, y0 + 2, IRON_L)
    outline_rect(x0, y0, x0 + 10, y0 + 15)
    put(x0 + 7, y0 + 16, BLOOD); put(x0 + 7, y0 + 18, BLOOD)          # dripping


def shackles(x, y_top, length):
    for i in range(length):
        put(x, y_top + i, IRON_L if i % 2 else (150, 146, 156))
        put(x - 1 + (i % 2) * 2, y_top + i, OUTL)
    disc(x, y_top + length + 1, 1.6, IRON_L)
    put(x, y_top + length + 1, (20, 18, 22))
    for k in range(rnd.randint(3, 6)):                               # blood dripping down the wall
        put(x + 1, y_top + length + 2 + k, BLOOD if k % 2 == 0 else BLOOD_D)


def stocks(x0, y0):                                                  # wooden pillory, 15 x 13
    shadow(x0 + 1, y0 + 11, x0 + 15, y0 + 14)
    rect(x0 + 7, y0 + 4, x0 + 8, y0 + 12, WOOD_D)                     # post
    rect(x0, y0, x0 + 15, y0 + 4, WOOD)                               # board
    rect(x0, y0, x0 + 15, y0, WOOD_L)
    rect(x0, y0 + 2, x0 + 15, y0 + 2, WOOD_D)                         # split line
    outline_rect(x0, y0, x0 + 15, y0 + 4)
    for hx in (x0 + 2, x0 + 7, x0 + 12):                              # holes for neck and wrists
        rect(hx, y0 + 1, hx + 1, y0 + 3, (12, 10, 12))
    rect(x0 + 5, y0 + 13, x0 + 10, y0 + 13, WOOD_D)                   # foot
    for (x, y) in [(x0 + 8, y0 + 5), (x0 + 3, y0 + 4), (x0 + 13, y0 + 4)]:
        put(x, y, BLOOD)


def skull(x, y):
    disc(x, y, 1.6, BONE)
    put(x - 1, y, OUTL); put(x + 1, y, OUTL); put(x, y + 1, BONE_D)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (-1, 2), (1, 2)):
        if get(int(x + dx), int(y + dy)) != BONE:
            put(x + dx, y + dy, OUTL)


def bones(x, y, seed):
    r = random.Random(seed)
    for _ in range(3):
        ang = r.uniform(0, 3.14)
        dx, dy = 2.5 * math.cos(ang), 2.5 * math.sin(ang)
        line(x - dx, y - dy, x + dx, y + dy, BONE)
        put(x - dx, y - dy, BONE_D); put(x + dx, y + dy, BONE_D)


def drain(cx, cy):
    rect(cx - 3, cy - 3, cx + 3, cy + 3, IRON_D)
    for x in range(cx - 2, cx + 3, 2):
        rect(x, cy - 2, x, cy + 2, (12, 10, 12))
    outline_rect(cx - 3, cy - 3, cx + 3, cy + 3)
    put(cx - 3, cy - 3, IRON_L)


drain(128, 80)
rack(22, 62)
iron_maiden(231, 52)
spiked_chair(38, 118)
cage(200, 118)
stocks(150, 106)
for (x, yt, ln) in [(52, 6, 4), (60, 6, 5), (68, 6, 3), (188, 6, 4), (196, 6, 5), (204, 6, 3)]:
    shackles(x, yt, ln)
for (x, y) in [(14, 22), (16, 140), (240, 140), (106, 18), (150, 18), (90, 144), (166, 92), (60, 90)]:
    skull(x, y)
for i, (x, y) in enumerate([(20, 30), (236, 30), (120, 144), (230, 100), (30, 100), (180, 144), (100, 60), (176, 66)]):
    bones(x, y, i)

# ------------------------------------------------------------ 8. spider webs
WEB = (210, 210, 214)


def web(cx, cy, qx, qy, size, seed):
    """Web in a corner at (cx,cy); (qx,qy) points into the open space."""
    r = random.Random(seed)
    base = math.atan2(qy, qx)
    spokes = [base - 0.78 + 1.56 * i / 3 for i in range(4)]
    drawn = set()

    def dot(x, y, a):
        k = (int(round(x)), int(round(y)))
        if k not in drawn:
            drawn.add(k)
            blend(x, y, WEB, a)
    for a in spokes:
        for d in range(2, size + 1):
            dot(cx + d * math.cos(a), cy + d * math.sin(a), 0.5)
    for ring in range(4, size + 1, 4):
        for i in range(len(spokes) - 1):
            a0, a1 = spokes[i], spokes[i + 1]
            steps = max(4, int(ring * (a1 - a0)) + 2)
            for k in range(steps + 1):
                t = k / steps
                a = a0 + (a1 - a0) * t
                d = ring - 1.2 * math.sin(math.pi * t)
                dot(cx + d * math.cos(a), cy + d * math.sin(a), 0.45)
    if r.random() < 0.6:
        sx, sy = cx + size * 0.6 * math.cos(base), cy + size * 0.6 * math.sin(base)
        put(sx, sy, (16, 12, 16)); put(sx + 1, sy, (16, 12, 16))
        for dx in (-1, 2):
            put(sx + dx, sy - 1, (40, 32, 40)); put(sx + dx, sy + 1, (40, 32, 40))


for i, (x, y, qx, qy, s) in enumerate([
        (10, 16, 1, 1, 16), (245, 16, -1, 1, 16), (11, 147, 1, -1, 14), (244, 147, -1, -1, 14),
        (111, 15, -1, 1, 9), (145, 15, 1, 1, 9), (10, 82, 1, 0.2, 9), (245, 90, -1, -0.2, 9)]):
    web(x, y, qx, qy, s, i)

# keep the unlit version before torches/lighting
unlit_base = [row[:] for row in px]

# ------------------------------------------------------------ 9. torches + lighting
TORCHES = [(38, 37, "post"), (106, 26, "post"), (158, 27, "post"), (223, 37, "post"),
           (35, 97, "post"), (97, 100, "post"), (165, 96, "post"), (243, 96, "post")]


def draw_torch(x, y, side, phase):
    # iron sconce + wooden handle
    if side == "post":                                               # free-standing iron torch post
        for xx in range(x - 3, x + 4):
            blend(xx, y + 9, (0, 0, 0), 0.45)
        rect(x - 2, y + 8, x + 2, y + 8, IRON_D)                     # tripod foot
        put(x - 3, y + 9, IRON_D); put(x + 3, y + 9, IRON_D)
        rect(x, y + 2, x, y + 7, IRON)                               # pole
        put(x, y + 3, IRON_L); put(x, y + 5, IRON_L)
        rect(x - 1, y + 1, x + 1, y + 1, IRON_L)                     # cup
        for (ox, oy) in [(-2, 1), (2, 1), (-1, 2), (1, 2), (-3, 8), (3, 8), (-1, 0), (1, 0)]:
            if get(x + ox, y + oy) not in (IRON, IRON_L, IRON_D):
                put(x + ox, y + oy, OUTL)
    elif side in ("face", "top"):
        rect(x - 1, y + 1, x + 1, y + 1, IRON_L)
        rect(x, y + 2, x, y + 4, WOOD_D)
        put(x, y + 1, IRON)
    elif side == "R":
        line(x - 3, y + 3, x, y + 1, IRON_L); rect(x, y + 1, x, y + 3, WOOD_D)
    else:
        line(x + 3, y + 3, x, y + 1, IRON_L); rect(x, y + 1, x, y + 3, WOOD_D)
    # flame (3 shapes for flicker)
    shapes = [
        ["..R..", ".ROR.", ".OYO.", ".OYO.", "..O.."],
        [".R...", "..RR.", ".OYO.", ".OYO.", "..O.."],
        ["...R.", ".RR..", ".OYO.", "OYWYO", ".OOO."],
    ][phase % 3]
    cols = {"R": (200, 50, 24), "O": (244, 132, 32), "Y": (255, 214, 90), "W": (255, 248, 210)}
    for j, row in enumerate(shapes):
        for i, ch in enumerate(row):
            if ch != ".":
                put(x - 2 + i, y - 4 + j, cols[ch])


def lit(base, phase):
    radius = [64, 67, 62][phase % 3]
    out = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            f = 0.0
            for (tx, ty, _) in TORCHES:
                d = math.hypot(x - tx, (y - ty) * 1.1)
                if d < radius:
                    f += (1 - d / radius) ** 1.9
            f = min(round(f * 5) / 5, 1.4)                  # banded light, pixel-art style
            c = base[y][x]
            out[y][x] = (clamp(c[0] * (0.20 + 1.20 * f)),
                         clamp(c[1] * (0.20 + 0.92 * f)),
                         clamp(c[2] * (0.28 + 0.58 * f)))
    return out


def render(phase):
    global px
    px = lit(unlit_base, phase)
    for (tx, ty, side) in TORCHES:                                   # warm halo + flame (unlit)
        for y in range(ty - 7, ty + 4):
            for x in range(tx - 6, tx + 7):
                d = math.hypot(x - tx, y - (ty - 2))
                if d < 6:
                    blend(x, y, (255, 170, 70), 0.28 * (1 - d / 6))
        draw_torch(tx, ty, side, phase + tx)
    img = Image.new("RGB", (W, H))
    img.putdata([c for row in px for c in row])
    return img


frames = [render(p) for p in range(3)]
frames[0].save(f"{OUT}/dungeon_map_1x.png")
frames[0].resize((W * S, H * S), Image.NEAREST).save(f"{OUT}/dungeon_map.png")

px = [row[:] for row in unlit_base]
for (tx, ty, side) in TORCHES:
    draw_torch(tx, ty, side, 0)
un = Image.new("RGB", (W, H)); un.putdata([c for row in px for c in row])
un.resize((W * S, H * S), Image.NEAREST).save(f"{OUT}/dungeon_map_unlit.png")

big = [f.resize((W * 4, H * 4), Image.NEAREST) for f in frames]
big[0].save(f"{OUT}/dungeon_flicker.gif", save_all=True, append_images=big[1:] + [big[1]],
            duration=[140, 110, 160, 120], loop=0)

mask = Image.new("L", (W, H))
mask.putdata([255 if FLOOR[y][x] else 0 for y in range(H) for x in range(W)])
mask.resize((W * S, H * S), Image.NEAREST).save(f"{OUT}/dungeon_walkable_mask.png")
print("ok")
