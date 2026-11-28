"""Build every sprite The Slayer needs and pack them into assets.js.

Reuses the sprite scripts in sprites/:
  make_monster_anims.py -> walk/attack sheets for the 4 monsters
  make_dungeon.py       -> the 3 torch-flicker frames of the arena
  make_gameover.py      -> the "Captured." game-over panel
The knight comes from "knight final.png" (8x upscale of the 1x sprite), and
the sword / shield are rebuilt from the grids in make_weapons.py.

Run:  python build_assets.py      (writes assets.js next to this file)
"""
import base64
import io
import json
import os
import runpy
import sys
import tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sprites")
TMP = tempfile.mkdtemp()
K = (14, 9, 16, 255)

assets, meta = {}, {}


def png_uri(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def run(script):
    argv = sys.argv
    sys.argv = ["x", TMP]
    try:
        return runpy.run_path(os.path.join(SRC, script))
    finally:
        sys.argv = argv


# ------------------------------------------------------------------ monsters
M = run("make_monster_anims.py")
for name, spec in M["ALL"].items():
    walk = M["frames_for"](spec, spec["walk"])
    atk = M["frames_for"](spec, spec["attack"])
    assets[name + "_walk"] = png_uri(M["sheet"](walk))
    assets[name + "_attack"] = png_uri(M["sheet"](atk))
    x0, y0, x1, y1 = walk[0].getbbox()
    w, h = walk[0].size
    meta[name] = dict(fw=w, fh=h, footY=y1 - 1, cx=(x0 + x1) // 2, top=y0)

# ------------------------------------------------------------------ dungeon
D = run("make_dungeon.py")
for i, f in enumerate(D["frames"]):
    assets[f"map{i}"] = png_uri(f.convert("RGB"))
meta["torches"] = [[t[0], t[1]] for t in D["TORCHES"]]

# ------------------------------------------------------------------ game over
run("make_gameover.py")
go = Image.open(os.path.join(TMP, "gameover_captured_drip.png")).convert("RGB")
assets["gameover"] = png_uri(go.resize((go.width // 6, go.height // 6), Image.NEAREST))

# ------------------------------------------------------------------ knight
src = Image.open(os.path.join(SRC, "knight final.png")).convert("RGBA")
small = src.resize((src.width // 8, src.height // 8), Image.NEAREST)
sp = small.load()
BG = sp[0, 0]
KW, KH = 33, 37                      # frame size; content padded 1px at the top
CROP_X = 2
base = {}
for y in range(36):
    for x in range(38):              # first of the two idle frames
        c = sp[x, y]
        if c != BG:
            base[(x - CROP_X, y + 1)] = c

VISOR = (6, 4, 10, 255)
RED, RED_M, RED_D = (164, 40, 52, 255), (126, 20, 36, 255), (78, 12, 26, 255)
GOLD, GOLD_DK, MAW = (168, 122, 60, 255), (108, 72, 34, 255), (40, 6, 14, 255)


def facing_down(g):
    """Visor nudged toward the middle so the knight looks at the camera."""
    out = dict(g)
    vis = [p for p, c in g.items() if c == VISOR and p[1] <= 18]
    for p in vis:
        out[p] = RED_M
    for (x, y) in vis:
        out[(x + 1, y)] = VISOR
    return out


def facing_up(g):
    """Back of the helmet and tabard: no visor, no emblem."""
    out = dict(g)
    for p, c in g.items():
        if c == VISOR and p[1] <= 18:
            out[p] = RED_M
        elif c == GOLD and p[1] >= 20:
            out[p] = RED_M
        elif c in (GOLD_DK, MAW) and p[1] >= 20:
            out[p] = RED_D
    return out


def mirror(g):
    return {(KW - 1 - x, y): c for (x, y), c in g.items()}


def step(g, planted_right):
    """Body bobs up 1px; one boot stays planted, the other lifts with the body."""
    split = 15                       # columns >= split belong to the viewer-right boot
    out = {}
    for x in range(KW):
        planted = (x >= split) == planted_right
        for y in range(KH):
            if planted and y >= 30:
                c = g.get((x, y))
            elif planted and y == 29:
                c = g.get((x, 29))
            else:
                c = g.get((x, y + 1))
            if c:
                out[(x, y)] = c
    return out


def to_img(g):
    img = Image.new("RGBA", (KW, KH), (0, 0, 0, 0))
    p = img.load()
    for (x, y), c in g.items():
        if 0 <= x < KW and 0 <= y < KH:
            p[x, y] = c
    return img


left = base
dirs = [facing_down(base), facing_up(base), left, mirror(left)]    # down, up, left, right
sheet = Image.new("RGBA", (KW * 3, KH * 4), (0, 0, 0, 0))
for r, g in enumerate(dirs):
    frames = [g, step(g, True), step(g, False)]
    for c, f in enumerate(frames):
        sheet.alpha_composite(to_img(f), (c * KW, r * KH))
assets["knight"] = png_uri(sheet)
meta["knight"] = dict(fw=KW, fh=KH, footY=35, cx=16)

# ------------------------------------------------------------------ weapons
C = {
    "O": (214, 160, 52), "S": (255, 226, 130), "o": (142, 96, 28),
    "N": (40, 34, 46), "n": (78, 72, 90), "Q": (236, 196, 128),
    "R": (126, 20, 36), "r": (78, 12, 26), "L": (164, 40, 52),
    "T": (168, 122, 60), "t": (108, 72, 34), "H": (136, 144, 160),
}
SWORD = [
    "....O....", "...SOo...", "...SOo...", "...SOo...", "...SOo...", "...SOo...",
    "...SOo...", "...SOo...", "...SOo...", "...SOo...", "...SOo...", "...SOo...",
    "...SOo...", ".tRRLRrt.", "....R....", "....r....", "....R....", "....r....",
    "...tTt...", "....t....",
]
SHIELD_SHAPE = [
    "############", "############", "############", "############", "############",
    "############", "############", "############", "############", ".##########.",
    ".##########.", "..########..", "..########..", "...######...", "....####....",
    ".....##.....",
]


def shield_grid():
    m = {(x, y) for y, r in enumerate(SHIELD_SHAPE) for x, c in enumerate(r) if c == "#"}

    def depth(p):
        d, frontier = 0, {p}
        while all(q in m for q in frontier):
            d += 1
            frontier = {(x + dx, y + dy) for (x, y) in frontier
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            if d > 8:
                break
        return d
    Wd = len(SHIELD_SHAPE[0])
    g = {}
    for (x, y) in m:
        d = depth((x, y))
        if d == 1:
            ch = "n" if (y == 0 and x < Wd - 3) or (x == 0 and y < 9) else "N"
        elif d == 2:
            ch = "r" if x >= Wd - 3 else "R"
            if y == 1 and x < Wd - 3:
                ch = "L"
        else:
            ch = "T"
            if 4 <= y <= 8 and (x in (3, Wd - 4)):
                ch = "R" if x == 3 else "r"
            elif x >= Wd - 4 or y >= 11:
                ch = "t"
            elif x == 3 or y == 2:
                ch = "Q"
        g[(x, y)] = ch
    for p in [(2, 0), (Wd - 3, 0), (0, 4), (Wd - 1, 4)]:
        g[p] = "H"
    return g


def outlined_img(g, w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = img.load()
    for (x, y) in g:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in g:
                p[x + dx + 1, y + dy + 1] = K
    for (x, y), ch in g.items():
        p[x + 1, y + 1] = C[ch] + (255,)
    return img


sword = {(x, y): ch for y, r in enumerate(SWORD) for x, ch in enumerate(r) if ch != "."}
assets["sword"] = png_uri(outlined_img(sword, 11, 22))
assets["shield"] = png_uri(outlined_img(shield_grid(), 14, 18))
meta["sword"] = dict(gx=5, gy=17)      # grip pixel
meta["shield"] = dict(gx=7, gy=8)

# ------------------------------------------------------------------ write
with open(os.path.join(HERE, "assets.js"), "w") as f:
    f.write("// generated by build_assets.py - do not edit\n")
    f.write("window.ASSETS = " + json.dumps(assets) + ";\n")
    f.write("window.META = " + json.dumps(meta, indent=1) + ";\n")
print("ok", {k: v for k, v in meta.items() if k != "torches"})
