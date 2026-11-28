"""Creepy medieval monster sprites: Behemoth, Blemmyes, Manticore, Witch.

Same method as the knight: parts drawn on layers, each layer gets a 1px
dark outline, composited back to front. Monsters face RIGHT.
"""
import math
import os
import random
import sys
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."

K = (14, 9, 16)


class Layer:
    def __init__(self):
        self.p = {}

    def set(self, x, y, c):
        self.p[(int(round(x)), int(round(y)))] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p[(x, y)] = c

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.p[(x, y)] = c

    def shaded_ellipse(self, cx, cy, rx, ry, light, mid, dark, lx=-0.5, ly=-0.6):
        """Ellipse lit from the top-left."""
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                nx, ny = (x - cx) / rx, (y - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    dot = nx * lx + ny * ly
                    self.p[(x, y)] = light if dot > 0.45 else (dark if dot < -0.35 else mid)

    def stroke(self, pts, r0, r1, c, steps=60):
        """Thick polyline through pts (Catmull-Rom-ish), radius r0 -> r1."""
        path = []
        for i in range(len(pts) - 1):
            p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, len(pts) - 1)]
            for k in range(steps):
                t = k / steps
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                path.append((x, y))
        path.append(pts[-1])
        n = len(path)
        for i, (x, y) in enumerate(path):
            r = r0 + (r1 - r0) * i / max(n - 1, 1)
            for yy in range(int(y - r) - 1, int(y + r) + 2):
                for xx in range(int(x - r) - 1, int(x + r) + 2):
                    if (xx - x) ** 2 + (yy - y) ** 2 <= r * r + 0.25:
                        self.p[(xx, yy)] = c
        return path

    def recolor(self, pred, c):
        for k in list(self.p):
            if pred(*k):
                self.p[k] = c

    def outlined(self):
        out = dict(self.p)
        for (x, y) in self.p:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in self.p:
                    out[(x + dx, y + dy)] = K
        return out


def compose(layers, w, h, ox=0, oy=0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for L in layers:
        for (x, y), c in L.outlined().items():
            x, y = x + ox, y + oy
            if 0 <= x < w and 0 <= y < h:
                px[x, y] = c + (255,)
    return img


def up(img, k, bg=None):
    if bg:
        b = Image.new("RGBA", img.size, bg + (255,))
        b.alpha_composite(img)
        img = b
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


# ======================================================================
# 1. BEHEMOTH — elephant-headed, pot-bellied brute with a mouth in its gut
# ======================================================================
def behemoth():
    HIDE_L, HIDE, HIDE_D = (124, 122, 104), (92, 92, 80), (58, 58, 54)
    BELLY_L, BELLY, BELLY_D = (184, 170, 140), (150, 136, 110), (110, 98, 80)
    BONE, BONE_D = (228, 214, 176), (160, 144, 108)
    GUM, MAW = (120, 30, 40), (40, 6, 14)
    EYE, PUPIL, VEIN = (226, 214, 120), (20, 10, 10), (190, 60, 50)
    L = []

    # far leg
    a = Layer(); a.rect(9, 32, 15, 38, HIDE_D)
    for x in (10, 12, 14): a.set(x, 38, BONE_D)
    L.append(a)
    # big ear flap (behind head)
    e = Layer(); e.shaded_ellipse(15, 12, 6.5, 8.5, HIDE, HIDE_D, (44, 44, 42))
    for (x, y) in [(13, 9), (14, 10), (14, 11), (13, 13), (12, 14), (15, 15), (16, 14)]:
        e.set(x, y, (104, 70, 72))                       # veins on the ear
    L.append(e)
    # pot belly
    b = Layer(); b.shaded_ellipse(19, 26, 13.5, 10.5, HIDE_L, HIDE, HIDE_D)
    b.shaded_ellipse(21, 27.5, 9.5, 7.5, BELLY_L, BELLY, BELLY_D)
    # stretch marks
    for (x, y) in [(13, 22), (14, 21), (27, 21), (28, 22), (12, 31), (29, 31)]:
        b.set(x, y, BELLY_D)
    # the belly mouth: a wide crooked grin full of teeth
    for x in range(13, 30):
        yc = 28 + 0.035 * (x - 21) ** 2 - (1 if x > 25 else 0) * 0.5
        top = round(yc - 1.6)
        bot = round(yc + 1.6)
        for y in range(top, bot + 1):
            b.set(x, y, MAW)
        b.set(x, top - 1, GUM)
        b.set(x, bot + 1, GUM)
        if x % 2 == 0:
            b.set(x, top, BONE)
            if x % 4 == 0:
                b.set(x, top + 1, BONE_D)
        if x % 3 == 0:
            b.set(x, bot, BONE)
    L.append(b)
    # near leg with toenails
    f = Layer(); f.rect(23, 32, 30, 38, HIDE)
    f.rect(23, 32, 24, 37, HIDE_L)
    for x in (24, 26, 28): f.set(x, 38, BONE)
    L.append(f)
    # head (a little higher, with a shadowed jowl underneath)
    h = Layer(); h.shaded_ellipse(25, 10, 8.5, 7.5, HIDE_L, HIDE, HIDE_D)
    h.recolor(lambda x, y: y >= 15, HIDE_D)
    for (x, y) in [(21, 6), (22, 7), (24, 5), (25, 6)]:
        h.set(x, y, HIDE_D)                              # forehead wrinkles
    # bulging bloodshot eye with a pin-prick pupil
    h.rect(27, 8, 30, 10, EYE)
    h.set(30, 10, VEIN); h.set(27, 8, VEIN)
    h.set(29, 9, PUPIL)
    h.rect(27, 7, 30, 7, HIDE_D)                         # heavy lid
    h.set(26, 11, HIDE_D); h.set(27, 11, HIDE_D)         # bag under the eye
    L.append(h)
    # trunk drooping down to the ground, with ring wrinkles
    t = Layer()
    path = t.stroke([(31, 14), (34, 18), (35, 24), (34, 29), (35, 33), (38, 34)], 2.4, 1.2, HIDE)
    for i, (x, y) in enumerate(path):
        if i % 14 == 0 and i > 10:
            t.set(x - 1, y, HIDE_D); t.set(x, y, HIDE_D); t.set(x + 1, y, HIDE_D)
    t.recolor(lambda x, y: x <= 32 and y < 30 and (x, y) in t.p and t.p[(x, y)] == HIDE, HIDE_L)
    L.append(t)
    # cracked tusk curving forward
    k = Layer(); k.stroke([(30, 17), (34, 19), (38, 18), (40, 14)], 1.4, 0.6, BONE)
    k.set(35, 19, BONE_D); k.set(38, 17, BONE_D)
    L.append(k)
    # thick arms wrapping round the belly, hands splayed on it
    for (pts, hand, c) in [([(8, 17), (6, 21), (9, 25)], (11, 25), HIDE),
                           ([(30, 16), (32, 19), (30, 22)], (28, 22), HIDE_L)]:
        arm = Layer(); arm.stroke(pts, 2.4, 2.0, c)
        arm.ellipse(hand[0], hand[1], 2.0, 1.6, HIDE_L)
        for i in range(3):                               # fat fingers spread on the belly
            arm.set(hand[0] - 1 + i, hand[1] + 2, HIDE)
        arm.set(pts[0][0], pts[0][1] + 1, HIDE_D)
        L.append(arm)
    return compose(L, 44, 42)


# ======================================================================
# 2. BLEMMYES — headless; a face stretched across the chest
# ======================================================================
def blemmyes():
    SK_L, SK, SK_D = (210, 186, 170), (176, 148, 136), (124, 98, 98)
    BRUISE, BRUISE_D = (128, 104, 128), (90, 70, 96)
    CLOTH, CLOTH_D = (88, 64, 46), (58, 40, 30)
    EYE, IRIS = (232, 226, 206), (30, 22, 24)
    MAW, GUM, TOOTH = (46, 8, 16), (130, 40, 50), (226, 216, 186)
    L = []
    rnd = random.Random(4)

    # thin legs, knobbly knees
    for x0, c in ((11, SK_D), (18, SK)):
        lg = Layer(); lg.rect(x0, 24, x0 + 2, 34, c)
        lg.rect(x0 - 1, 29, x0 + 3, 30, c)               # knee
        lg.rect(x0, 35, x0 + 4, 36, c)                   # foot, toes forward
        L.append(lg)
    # torso — wide, headless, hunched
    t = Layer()
    t.rect(7, 6, 24, 24, SK)                           # broad block, no neck, no head
    t.rect(9, 4, 22, 5, SK)
    t.rect(8, 5, 23, 5, SK)
    t.recolor(lambda x, y: x <= 9 or y <= 5, SK_L)
    t.recolor(lambda x, y: x >= 22, SK_D)
    for (x, y) in [(7, 6), (24, 6), (8, 5), (23, 5)]:
        t.p.pop((x, y), None)                           # rounded shoulders
    # arms grown from the same flesh: thick at the shoulder, tapering, no seam
    near = t.stroke([(8, 8), (4.5, 13), (3.5, 20), (3.5, 27)], 2.5, 1.2, SK)
    for (x, y) in near[:70]:
        t.set(x - 1, y, SK_L)                           # light along the outer edge
    for dx in (-1, 0, 1):
        t.stroke([(3.5 + dx * 0.7, 27), (3.5 + dx * 1.2, 30), (3.5 + dx * 1.6 + 0.6, 31)], 0.5, 0.5, SK)
    far = t.stroke([(22, 9), (27, 12.5), (31, 12)], 2.0, 1.1, SK)
    for (x, y) in far[20:]:
        t.set(x, y + 1, SK_D)                           # shadow on the underside
    t.ellipse(32, 12, 1.6, 1.6, SK)
    for (ex, ey) in [(36, 9), (37, 12), (36, 15)]:
        t.stroke([(32.5, 12), ((32.5 + ex) / 2 + 0.5, (12 + ey) / 2), (ex, ey)], 0.5, 0.45, SK)
        t.set(ex, ey, TOOTH)
    # soft creases where the arms leave the body, so they still read as arms
    CREASE = (100, 76, 80)
    for y in range(14, 27):
        if (6, y) in t.p:
            t.set(6, y, CREASE)
    for x in range(23, 27):
        t.set(x, 14 if x < 25 else 13, CREASE)
    # mottled bruise patches
    for _ in range(7):
        cx, cy = rnd.randint(8, 23), rnd.randint(5, 23)
        for _ in range(5):
            x, y = cx + rnd.randint(-1, 1), cy + rnd.randint(-1, 1)
            if (x, y) in t.p:
                t.set(x, y, BRUISE if rnd.random() < 0.7 else BRUISE_D)
    # eyes on the shoulders — mismatched, sunken, heavy lids
    t.rect(9, 8, 12, 10, BRUISE_D); t.rect(10, 9, 12, 10, EYE); t.set(11, 9, IRIS)
    t.rect(16, 7, 21, 11, BRUISE_D); t.rect(17, 8, 21, 10, EYE); t.rect(19, 8, 20, 10, IRIS)
    t.set(17, 8, BRUISE_D)
    t.rect(9, 7, 12, 7, K); t.rect(16, 6, 21, 6, K)       # brows
    # nose
    t.set(14, 12, SK_D); t.set(14, 13, SK_D); t.set(15, 14, SK_D); t.set(13, 14, SK_D)
    # stomach-mouth: a wide lopsided grin
    for x in range(9, 23):
        yc = 18 + 0.05 * (x - 15) ** 2 + (0.6 if x > 18 else 0)
        top, bot = round(yc - 1.2), round(yc + 1.4)
        for y in range(top, bot + 1):
            t.set(x, y, MAW)
        t.set(x, top - 1, GUM); t.set(x, bot + 1, GUM)
        if x % 2:
            t.set(x, top, TOOTH)
        if x % 2 == 0 and 11 < x < 21:
            t.set(x, bot, TOOTH)
    # navel where a chin would be... and a few ribs
    for y in (14, 16): t.rect(19, y, 22, y, SK_D)
    L.append(t)
    # ragged loincloth
    c = Layer(); c.rect(9, 23, 22, 25, CLOTH)
    for x in range(9, 23):
        drop = (x * 7) % 4
        c.rect(x, 26, x, 26 + drop, CLOTH if x % 3 else CLOTH_D)
    c.rect(9, 23, 22, 23, CLOTH_D)
    L.append(c)
    return compose(L, 40, 38)


# ======================================================================
# 3. MANTICORE — gaunt lion body, a grinning human face, spiked tail
# ======================================================================
def manticore():
    FUR_L, FUR, FUR_D = (184, 146, 86), (148, 110, 60), (98, 70, 40)
    MANE, MANE_D, MANE_L = (82, 50, 34), (52, 30, 22), (118, 76, 48)
    FACE_L, FACE, FACE_D = (226, 196, 168), (198, 162, 134), (150, 114, 94)
    BEARD, BEARD_D = (70, 46, 34), (44, 28, 22)
    EYE, MAW, TOOTH = (238, 236, 220), (40, 6, 14), (232, 222, 190)
    SPIKE, SPIKE_D = (210, 200, 176), (140, 130, 110)
    CLAW = (226, 216, 196)
    L = []

    # spiked tail arching over the back, ending in a burst of quills
    t = Layer()
    t.stroke([(11, 19), (6, 15), (4, 9), (6, 4)], 1.3, 1.0, FUR_D)
    L.append(t)
    sp = Layer()
    for i in range(10):
        ang = math.radians(i * 36 + 10)
        for r in range(1, 5):
            sp.set(6 + r * math.cos(ang), 4 - r * math.sin(ang) + 0.5, SPIKE if r < 4 else SPIKE_D)
    sp.ellipse(6, 4.5, 1.6, 1.6, SPIKE_D)
    L.append(sp)
    # far legs (behind), tapered
    for pts in ([(17, 21), (16, 26), (16, 30)], [(32, 21), (33, 26), (33, 30)]):
        lg = Layer(); lg.stroke(pts, 1.9, 1.2, FUR_D)
        lg.ellipse(pts[-1][0] + 0.8, 30.8, 1.8, 1.0, FUR_D)
        L.append(lg)
    # body: haunch + tucked waist + deep chest + near legs, all one shape
    b = Layer()
    b.ellipse(14.5, 18, 6.2, 6.0, FUR)                    # haunch
    b.ellipse(29, 17.5, 7.2, 6.6, FUR)                     # chest
    b.ellipse(22, 17, 12, 4.6, FUR)                        # waist (tucked belly)
    b.stroke([(14, 20), (12.5, 25), (12, 30)], 2.6, 1.4, FUR)
    b.stroke([(29, 20), (29.5, 25), (29.5, 30)], 2.4, 1.4, FUR)
    b.ellipse(12.8, 30.8, 2.3, 1.1, FUR)                   # paws
    b.ellipse(30.3, 30.8, 2.3, 1.1, FUR)
    shape = set(b.p)

    def run(x, y, dx, dy):
        n = 0
        while (x + dx * (n + 1), y + dy * (n + 1)) in shape and n < 4:
            n += 1
        return n
    for (x, y) in shape:                                   # soft 3-tone shading from the shape itself
        up_, dn, lf, rt = run(x, y, 0, -1), run(x, y, 0, 1), run(x, y, -1, 0), run(x, y, 1, 0)
        c = FUR
        if up_ <= 1 or (lf == 0 and y >= 23):
            c = FUR_L
        if dn == 0 or (rt == 0 and y >= 23) or (dn == 1 and 17 <= x <= 25):
            c = FUR_D
        b.p[(x, y)] = c
    RIB = (126, 92, 52)
    for x in (21, 23, 25):                                 # faint ribs under the skin
        for y in (17, 18, 19):
            q = (x + (y - 17) // 2, y)
            if q in shape:
                b.p[q] = RIB
    for px_ in (12.8, 30.3):                               # pale claws
        b.set(px_ + 1, 31, CLAW); b.set(px_ + 2, 31, CLAW)
    L.append(b)
    # shaggy mane
    m = Layer(); m.ellipse(37, 15, 7.5, 9.5, MANE)
    rnd = random.Random(2)
    for i in range(16):                                   # ragged fringe
        ang = math.radians(i * 22.5)
        x = 37 + 8.5 * math.cos(ang); y = 15 - 10.3 * math.sin(ang)
        if x < 42 or abs(math.sin(ang)) > 0.6:
            m.set(x, y, MANE_D if i % 2 else MANE)
    for (x, y) in list(m.p):
        if rnd.random() < 0.25:
            m.set(x, y, MANE_D if rnd.random() < 0.6 else MANE_L)
    L.append(m)
    # the human face: pale, staring, grinning with rows of teeth
    f = Layer(); f.shaded_ellipse(41, 13.5, 4.6, 5.6, FACE_L, FACE, FACE_D)
    f.rect(38, 11, 44, 11, FACE_D)                         # brow shadow
    f.rect(38, 12, 39, 12, EYE); f.rect(42, 12, 43, 12, EYE)
    f.set(39, 12, K); f.set(42, 12, K)                     # tiny pupils, eyes too far apart
    f.set(41, 13, FACE_D); f.set(41, 14, FACE_D)           # nose
    for x in range(37, 46):                                # grin far too wide
        yc = 16.5 - 0.12 * (x - 41) ** 2 * -1
        y0 = round(16 + 0.1 * (x - 41) ** 2 * -1 + 0.5)
        f.set(x, 16, MAW); f.set(x, 17, MAW)
        f.set(x, 16, TOOTH if x % 2 else MAW)
        f.set(x, 17, TOOTH if x % 2 == 0 else MAW)
    f.set(37, 15, MAW); f.set(45, 15, MAW)                 # corners curl up
    L.append(f)
    # pointed beard
    bd = Layer()
    for y in range(18, 24):
        w = max(0, 4 - (y - 18) * 0.7)
        bd.rect(round(41 - w), y, round(41 + w), y, BEARD)
    bd.rect(40, 19, 40, 21, BEARD_D); bd.rect(42, 20, 42, 22, BEARD_D)
    L.append(bd)
    return compose(L, 50, 35, 2, 1)


# ======================================================================
# 4. WITCH — a hooded, faceless shroud in tatters, with one long hand
# ======================================================================
def witch():
    CL_L, CL, CL_D, CL_DD = (128, 122, 136), (92, 86, 102), (60, 56, 70), (40, 36, 48)
    VOID, GLOW = (4, 2, 8), (196, 232, 96)
    BONE, BONE_D = (214, 206, 186), (150, 140, 124)
    L = []
    rnd = random.Random(8)

    # far sleeve
    s = Layer()
    for y in range(14, 29):
        w = 3 + (y - 14) * 0.35
        s.rect(round(24), y, round(24 + w), y, CL_D)
    for x in range(24, 32):                                # tattered sleeve ends
        s.rect(x, 29, x, 29 + (x * 5) % 4, CL_D)
    L.append(s)
    # main shroud, widening and shredding toward the bottom
    c = Layer()
    for y in range(12, 36):
        half = 6 + (y - 12) * 0.38
        c.rect(round(17 - half), y, round(17 + half), y, CL)
    for x in range(5, 30):                                 # hanging rags of uneven length
        n = rnd.choice([0, 1, 2, 3, 4, 5, 5])
        if (x + 1) % 4 == 0:
            n = 0
        c.rect(x, 36, x, 35 + n, CL if x % 3 else CL_D)
    # long vertical folds
    for x0 in (11, 15, 19, 23):
        for y in range(16, 40):
            if (x0, y) in c.p and (y + x0) % 7 != 0:
                c.set(x0 + (y // 9) % 2 - 0, y, CL_D)
    c.recolor(lambda x, y: x <= 9 and y > 18, CL_L)
    c.recolor(lambda x, y: x >= 26, CL_D)
    L.append(c)
    # hood
    h = Layer(); h.shaded_ellipse(17, 9, 7, 8, CL_L, CL, CL_D)
    h.set(17, 0, CL); h.set(18, 1, CL); h.set(19, 1, CL)   # peak drooping back
    # the void inside the hood, two uneven pin-prick lights
    h.ellipse(17.5, 10.5, 3.6, 4.6, VOID)
    h.rect(14, 6, 21, 6, CL_DD)
    h.set(16, 10, GLOW); h.set(19, 11, GLOW)
    L.append(h)
    # near sleeve hanging open, ragged
    n = Layer()
    for y in range(14, 29):
        w = 3 + (y - 14) * 0.38
        n.rect(round(10 - w), y, 10, y, CL)
    for x in range(3, 11):
        n.rect(x, 29, x, 29 + (x * 3) % 5, CL if x % 2 else CL_D)
    n.recolor(lambda x, y: x <= 5, CL_L)
    L.append(n)
    # one far-too-long bony hand reaching out of the far sleeve
    hand = Layer()
    hand.stroke([(28, 23), (32, 23)], 0.9, 0.8, BONE_D)        # thin wrist
    hand.ellipse(32.5, 23.5, 1.3, 1.2, BONE)
    for pts in ([(33, 23), (36, 22), (38, 24)],
                [(33, 24), (36, 25), (37, 28)],
                [(32, 25), (34, 27), (34, 30)]):
        hand.stroke(pts, 0.5, 0.45, BONE)
        hand.set(pts[-1][0], pts[-1][1], BONE_D)               # dark nail tips
    L.append(hand)
    return compose(L, 40, 42)


# ======================================================================
monsters = {
    "behemoth": behemoth(),
    "blemmyes": blemmyes(),
    "manticore": manticore(),
    "witch": witch(),
}
BG = (206, 200, 186)
for name, img in monsters.items():
    img.save(f"{OUT}/{name}.png")
    up(img, 8, BG).save(f"{OUT}/{name}_x8.png")

# line-up with the knight for scale, bottom-aligned
knight_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knight_v9", "knight_32x36.png")
row = [Image.open(knight_path)] if os.path.exists(knight_path) else []
row += list(monsters.values())
gap = 6
W = sum(i.width for i in row) + gap * (len(row) + 1)
H = max(i.height for i in row) + 8
sheet = Image.new("RGBA", (W, H), BG + (255,))
x = gap
for im in row:
    sheet.alpha_composite(im, (x, H - 4 - im.height))
    x += im.width + gap
up(sheet, 6).save(f"{OUT}/monsters_lineup.png")
print("ok", {k: v.size for k, v in monsters.items()})
