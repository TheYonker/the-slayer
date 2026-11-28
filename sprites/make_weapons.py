"""Sword + shield sprites for the knight (v9), plus an equipped preview.

Weapon sprites are separate transparent PNGs. Each has a GRIP point:
place that pixel on the knight's fist to equip it.
"""
import os
import runpy
import sys
import tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else "."

# reuse the knight's parts, palette and renderer
_argv = sys.argv
sys.argv = ["x", tempfile.mkdtemp()]
K = runpy.run_path(os.path.join(HERE, "make_knight_v9.py"))
sys.argv = _argv
Layer, build, render, C, YOFF = K["Layer"], K["build"], K["render"], K["C"], K["YOFF"]

C.update({
    "O": (214, 160, 52),    # gold
    "S": (255, 226, 130),   # gold shine
    "o": (142, 96, 28),     # gold dark
    "N": (40, 34, 46),      # iron rim
    "n": (78, 72, 90),      # iron rim highlight
    "Q": (236, 196, 128),   # tan light
})

# ---------------------------------------------------------------- sword
SWORD = [
    "....O....",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    "...SOo...",
    ".tRRLRrt.",
    "....R....",
    "....r....",
    "....R....",
    "....r....",
    "...tTt...",
    "....t....",
]
SWORD_GRIP = (4, 16)          # middle of the grip, inside the fist
SWORD_GUARD_ROW = 13          # rows below this go behind the hand


def grid_layer(rows, ox=0, oy=0, row_from=0, row_to=None):
    L = Layer()
    for y, row in enumerate(rows[row_from:row_to], start=row_from):
        for x, ch in enumerate(row):
            if ch != ".":
                L.set(x + ox, y + oy, ch)
    return L


# ---------------------------------------------------------------- shield
SHIELD_SHAPE = [
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    "############",
    ".##########.",
    ".##########.",
    "..########..",
    "..########..",
    "...######...",
    "....####....",
    ".....##.....",
]


def shield_grid():
    m = {(x, y) for y, r in enumerate(SHIELD_SHAPE) for x, c in enumerate(r) if c == "#"}

    def depth(p):  # steps to the outside of the shape
        d = 0
        frontier = {p}
        while all(q in m for q in frontier):
            d += 1
            frontier = {(x + dx, y + dy) for (x, y) in frontier
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            if d > 8:
                break
        return d

    W = len(SHIELD_SHAPE[0])
    g = {}
    for (x, y) in m:
        d = depth((x, y))
        if d == 1:                                  # iron rim
            ch = "n" if (y == 0 and x < W - 3) or (x == 0 and y < 9) else "N"
        elif d == 2:                                # crimson border
            ch = "r" if x >= W - 3 else "R"
            if y == 1 and x < W - 3:
                ch = "L"
        else:                                       # tan panel with a pinched waist
            ch = "T"
            if 4 <= y <= 8 and (x in (3, W - 4)):
                ch = "R" if x == 3 else "r"
            elif x >= W - 4 or y >= 11:
                ch = "t"
            elif x == 3 or y == 2:
                ch = "Q"
        g[(x, y)] = ch
    # a couple of rivets on the rim
    for p in [(2, 0), (W - 3, 0), (0, 4), (W - 1, 4)]:
        g[p] = "H"
    return g


SHIELD = shield_grid()
SHIELD_GRIP = (6, 7)          # handle on the back of the shield


def save_sprite(layer_dict, w, h, name, ox=1, oy=1):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for (x, y), ch in layer_dict.items():
        X, Y = x + ox, y + oy
        if 0 <= X < w and 0 <= Y < h:
            px[X, Y] = C[ch] + (255,)
    img.save(f"{OUT}/{name}.png")
    big = Image.new("RGBA", (w, h), (206, 200, 186, 255))
    big.alpha_composite(img)
    big.resize((w * 10, h * 10), Image.NEAREST).save(f"{OUT}/{name}_x10.png")
    return img


sword_full = grid_layer(SWORD)
save_sprite(sword_full.outlined(), 11, 22, "sword")          # 1px border for the outline
sh = Layer()
for p, ch in SHIELD.items():
    sh.set(p[0], p[1], ch)
save_sprite(sh.outlined(), 14, 18, "shield")

# ---------------------------------------------------------------- equipped preview
FRONT_FIST = (7.5, 24.6)      # knight-local coords (before YOFF)
BACK_FIST = (23.5, 24.6)
sx = round(FRONT_FIST[0] - SWORD_GRIP[0] - 0.5)
sy = round(FRONT_FIST[1] - SWORD_GRIP[1])
grip_part = grid_layer(SWORD, sx, sy, row_from=SWORD_GUARD_ROW + 1)
blade_part = grid_layer(SWORD, sx, sy, row_to=SWORD_GUARD_ROW + 1)
shx = round(BACK_FIST[0] - SHIELD_GRIP[0] + 1)
shy = round(BACK_FIST[1] - SHIELD_GRIP[1])
front = Layer()
for (x, y), ch in blade_part.p.items():
    front.set(x, y, ch)
for (x, y), ch in SHIELD.items():
    front.set(x + shx, y + shy, ch)

PAD_X, PAD_Y = 8, 4
prev = render(build(0), size=(32 + 2 * PAD_X, 36 + PAD_Y + 2),
              off=(PAD_X, PAD_Y + YOFF), extra_before_front_arm=grip_part, extra_after=front)
bg = Image.new("RGBA", prev.size, (206, 200, 186, 255))
bg.alpha_composite(prev)
bg.resize((bg.width * 8, bg.height * 8), Image.NEAREST).save(f"{OUT}/knight_equipped_preview.png")
prev.save(f"{OUT}/knight_equipped_48x42.png")

# where to put each weapon's top-left corner on the 32x36 knight sprite
print("sword top-left on knight sprite:", (sx - 1, sy - 1 + YOFF), " grip pixel in sword.png:", (SWORD_GRIP[0] + 1, SWORD_GRIP[1] + 1))
print("shield top-left on knight sprite:", (shx - 1, shy - 1 + YOFF), " grip pixel in shield.png:", (SHIELD_GRIP[0] + 1, SHIELD_GRIP[1] + 1))
