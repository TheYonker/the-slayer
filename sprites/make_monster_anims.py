"""Walk + attack animations for the four monsters (all face RIGHT).

Each monster is a function of a `pose` dict, so every frame is drawn from
the same parts as the still sprite. Exports per monster:
  <name>_walk.png / <name>_attack.png  - horizontal sprite sheets (1x, transparent)
  <name>_walk.gif / <name>_attack.gif  - enlarged looping previews
  <name>_overview.png                  - both rows enlarged, for viewing
"""
import math
import random
import sys
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
K = (14, 9, 16)
BG = (206, 200, 186)


class Layer:
    def __init__(self, outline=True):
        self.p = {}
        self.outline = outline

    def set(self, x, y, c):
        self.p[(int(round(x)), int(round(y)))] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.p[(x, y)] = c

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.p[(x, y)] = c

    def shaded_ellipse(self, cx, cy, rx, ry, light, mid, dark, lx=-0.5, ly=-0.6):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                nx, ny = (x - cx) / rx, (y - cy) / ry
                if nx * nx + ny * ny <= 1.0:
                    dot = nx * lx + ny * ly
                    self.p[(x, y)] = light if dot > 0.45 else (dark if dot < -0.35 else mid)

    def stroke(self, pts, r0, r1, c, steps=60):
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

    def shifted(self, dx, dy):
        L = Layer(self.outline)
        L.p = {(x + dx, y + dy): c for (x, y), c in self.p.items()}
        return L

    def outlined(self):
        if not self.outline:
            return self.p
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


def claw(layer, hand, ang, color, tip, length=4.5, spread=38, palm=1.6):
    """Palm at `hand`, three long fingers fanned around direction `ang` (deg, 0 = right, up +)."""
    layer.ellipse(hand[0], hand[1], palm, palm, color)
    for k in (-1, 0, 1):
        a = math.radians(ang + k * spread)
        ex, ey = hand[0] + length * math.cos(a), hand[1] - length * math.sin(a)
        am = math.radians(ang + k * spread * 0.6)
        mx, my = hand[0] + length * 0.55 * math.cos(am), hand[1] - length * 0.55 * math.sin(am)
        layer.stroke([hand, (mx, my), (ex, ey)], 0.5, 0.45, color)
        layer.set(ex, ey, tip)


# ======================================================================
# BEHEMOTH
# ======================================================================
def behemoth(p):
    HIDE_L, HIDE, HIDE_D = (124, 122, 104), (92, 92, 80), (58, 58, 54)
    BELLY_L, BELLY, BELLY_D = (184, 170, 140), (150, 136, 110), (110, 98, 80)
    BONE, BONE_D = (228, 214, 176), (160, 144, 108)
    GUM, MAW = (120, 30, 40), (40, 6, 14)
    EYE, PUPIL, VEIN = (226, 214, 120), (20, 10, 10), (190, 60, 50)
    lean, bob = p.get("lean", 0), p.get("bob", 0)
    fl, bl = p.get("fl", (0, 0)), p.get("bl", (0, 0))
    sway, m, spread = p.get("sway", 0), p.get("mouth", 1.6), p.get("spread", 0)
    U = (lean, bob)
    L = []

    a = Layer(); a.rect(9 + bl[0], 32 + bl[1], 15 + bl[0], 38 + bl[1], HIDE_D)
    for x in (10, 12, 14): a.set(x + bl[0], 38 + bl[1], BONE_D)
    L.append(a)

    e = Layer(); e.shaded_ellipse(15, 12, 6.5, 8.5, HIDE, HIDE_D, (44, 44, 42))
    for (x, y) in [(13, 9), (14, 10), (14, 11), (13, 13), (12, 14), (15, 15), (16, 14)]:
        e.set(x, y, (104, 70, 72))
    L.append(e.shifted(*U))

    b = Layer(); b.shaded_ellipse(19, 26, 13.5, 10.5, HIDE_L, HIDE, HIDE_D)
    b.shaded_ellipse(21, 27.5, 9.5, 7.5, BELLY_L, BELLY, BELLY_D)
    for (x, y) in [(13, 22), (14, 21), (27, 21), (28, 22), (12, 31), (29, 31)]:
        b.set(x, y, BELLY_D)
    for x in range(13, 30):
        yc = 28 + 0.035 * (x - 21) ** 2 - (1 if x > 25 else 0) * 0.5
        top, bot = round(yc - m), round(yc + m)
        for y in range(top, bot + 1):
            b.set(x, y, MAW)
        b.set(x, top - 1, GUM); b.set(x, bot + 1, GUM)
        if x % 2 == 0:
            b.set(x, top, BONE)
            if x % 4 == 0 and m > 1:
                b.set(x, top + 1, BONE_D)
        if x % 3 == 0:
            b.set(x, bot, BONE)
        if m > 2.5 and 17 <= x <= 25:                      # tongue in the gaping gut
            b.set(x, bot - 1, GUM)
    if m > 2.5:
        b.set(19, round(28 + m) + 2, GUM); b.set(19, round(28 + m) + 3, GUM)   # drool
    L.append(b.shifted(*U))

    f = Layer(); f.rect(23 + fl[0], 32 + fl[1], 30 + fl[0], 38 + fl[1], HIDE)
    f.rect(23 + fl[0], 32 + fl[1], 24 + fl[0], 37 + fl[1], HIDE_L)
    for x in (24, 26, 28): f.set(x + fl[0], 38 + fl[1], BONE)
    L.append(f)

    h = Layer(); h.shaded_ellipse(25, 10, 8.5, 7.5, HIDE_L, HIDE, HIDE_D)
    h.recolor(lambda x, y: y >= 15, HIDE_D)
    for (x, y) in [(21, 6), (22, 7), (24, 5), (25, 6)]:
        h.set(x, y, HIDE_D)
    h.rect(27, 8, 30, 10, EYE)
    h.set(30, 10, VEIN); h.set(27, 8, VEIN); h.set(29, 9, PUPIL)
    h.rect(27, 7, 30, 7, HIDE_D)
    h.set(26, 11, HIDE_D); h.set(27, 11, HIDE_D)
    L.append(h.shifted(*U))

    t = Layer()
    path = t.stroke([(31, 14), (34, 18), (35 + sway * 0.5, 24), (34 + sway, 29), (35 + sway, 33 - bob), (38 + sway, 34 - bob)], 2.4, 1.2, HIDE)
    for i, (x, y) in enumerate(path):
        if i % 14 == 0 and i > 10:
            t.set(x - 1, y, HIDE_D); t.set(x, y, HIDE_D); t.set(x + 1, y, HIDE_D)
    t.recolor(lambda x, y: x <= 32 and y < 30 and t.p.get((x, y)) == HIDE, HIDE_L)
    L.append(t.shifted(*U))

    k = Layer(); k.stroke([(30, 17), (34, 19), (38, 18), (40, 14)], 1.4, 0.6, BONE)
    k.set(35, 19, BONE_D); k.set(38, 17, BONE_D)
    L.append(k.shifted(*U))

    for (pts, hand, c, s) in [([(8, 17), (6, 21), (9, 25)], (11, 25), HIDE, -spread),
                              ([(30, 16), (32, 19), (30, 22)], (28, 22), HIDE_L, spread)]:
        pts = [(x + (s if i else 0), y) for i, (x, y) in enumerate(pts)]
        hand = (hand[0] + s, hand[1])
        arm = Layer(); arm.stroke(pts, 2.4, 2.0, c)
        arm.ellipse(hand[0], hand[1], 2.0, 1.6, HIDE_L)
        for i in range(3):
            arm.set(hand[0] - 1 + i, hand[1] + 2, HIDE)
        arm.set(pts[0][0], pts[0][1] + 1, HIDE_D)
        L.append(arm.shifted(*U))
    return L


BEHEMOTH = dict(
    fn=behemoth, size=(54, 46), off=(4, 3),
    walk=[dict(bob=1), dict(fl=(1, -2), bl=(-1, 0), sway=1),
          dict(bob=1), dict(fl=(-1, 0), bl=(1, -2), sway=-1)],
    attack=[dict(lean=-2, mouth=0.7, spread=-1, bl=(-1, 0)),          # brace, gut clenched
            dict(lean=0, mouth=3.4, spread=1, sway=-1),               # gut gapes open
            dict(lean=3, mouth=0.6, fl=(2, 0), bob=1, sway=2),        # lunging chomp
            dict(lean=1, mouth=1.6)],                                 # recover
)


# ======================================================================
# BLEMMYES
# ======================================================================
def blemmyes(p):
    SK_L, SK, SK_D = (210, 186, 170), (176, 148, 136), (124, 98, 98)
    BRUISE, BRUISE_D = (128, 104, 128), (90, 70, 96)
    CLOTH, CLOTH_D = (88, 64, 46), (58, 40, 30)
    EYE, IRIS = (232, 226, 206), (30, 22, 24)
    MAW, GUM, TOOTH = (46, 8, 16), (130, 40, 50), (226, 216, 186)
    CREASE = (100, 76, 80)
    bob, lean = p.get("bob", 0), p.get("lean", 0)
    ll, rl = p.get("ll", (0, 0)), p.get("rl", (0, 0))
    sway, m = p.get("sway", 0), p.get("mouth", 1.2)
    far = p.get("far", [(22, 9), (27, 12.5), (31, 12)])
    far_ang = p.get("far_ang", 0)
    U = (lean, bob)
    L = []
    rnd = random.Random(4)

    for x0, c, lg_ in ((11, SK_D, ll), (18, SK, rl)):
        lg = Layer(); dx, dy = lg_
        lg.rect(x0 + dx, 24 + dy, x0 + 2 + dx, 34 + dy, c)
        lg.rect(x0 - 1 + dx, 29 + dy, x0 + 3 + dx, 30 + dy, c)
        lg.rect(x0 + dx, 35 + dy, x0 + 4 + dx, 36 + dy, c)
        L.append(lg)

    t = Layer()
    t.rect(7, 6, 24, 24, SK); t.rect(9, 4, 22, 5, SK); t.rect(8, 5, 23, 5, SK)
    t.recolor(lambda x, y: x <= 9 or y <= 5, SK_L)
    t.recolor(lambda x, y: x >= 22, SK_D)
    for q in [(7, 6), (24, 6), (8, 5), (23, 5)]:
        t.p.pop(q, None)
    near = t.stroke([(8, 8), (4.5, 13), (3.5 + sway * 0.5, 20), (3.5 + sway, 27)], 2.5, 1.2, SK)
    for (x, y) in near[:70]:
        t.set(x - 1, y, SK_L)
    hx = 3.5 + sway
    for dx in (-1, 0, 1):
        t.stroke([(hx + dx * 0.7, 27), (hx + dx * 1.2, 30), (hx + dx * 1.6 + 0.6, 31)], 0.5, 0.5, SK)
    farp = t.stroke(far, 2.0, 1.1, SK)
    for (x, y) in farp[20:]:
        t.set(x, y + 1, SK_D)
    claw(t, far[-1], far_ang, SK, TOOTH, length=4.6, spread=38)
    for y in range(14, 27):
        if (6, y) in t.p:
            t.set(6, y, CREASE)
    if far[-1] == (31, 12):
        for x in range(23, 27):
            t.set(x, 14 if x < 25 else 13, CREASE)
    for _ in range(7):
        cx, cy = rnd.randint(8, 23), rnd.randint(5, 23)
        for _ in range(5):
            x, y = cx + rnd.randint(-1, 1), cy + rnd.randint(-1, 1)
            if 7 <= x <= 24 and 4 <= y <= 24:
                t.set(x, y, BRUISE if rnd.random() < 0.7 else BRUISE_D)
    # eyes widen when it screams
    wide = m > 2
    t.rect(9, 8, 12, 10, BRUISE_D); t.rect(10, 9 - wide, 12, 10, EYE); t.set(11, 9, IRIS)
    t.rect(16, 7, 21, 11, BRUISE_D); t.rect(17, 8 - wide, 21, 10, EYE); t.rect(19, 8, 20, 10, IRIS)
    t.set(17, 8, BRUISE_D)
    t.rect(9, 7 - wide, 12, 7 - wide, K); t.rect(16, 6 - wide, 21, 6 - wide, K)
    t.set(14, 12, SK_D); t.set(14, 13, SK_D); t.set(15, 14, SK_D); t.set(13, 14, SK_D)
    for x in range(9, 23):
        yc = 18 + 0.05 * (x - 15) ** 2 + (0.6 if x > 18 else 0)
        top, bot = round(yc - m), round(yc + m + 0.2)
        for y in range(top, bot + 1):
            t.set(x, y, MAW)
        t.set(x, top - 1, GUM); t.set(x, bot + 1, GUM)
        if x % 2:
            t.set(x, top, TOOTH)
        if x % 2 == 0 and 11 < x < 21:
            t.set(x, bot, TOOTH)
    for y in (14, 16):
        t.rect(19, y, 22, y, SK_D)
    L.append(t.shifted(*U))

    c = Layer(); c.rect(9, 23, 22, 25, CLOTH)
    for x in range(9, 23):
        drop = (x * 7 + bob * 2) % 4
        c.rect(x, 26, x, 26 + drop, CLOTH if x % 3 else CLOTH_D)
    c.rect(9, 23, 22, 23, CLOTH_D)
    L.append(c.shifted(*U))

    if p.get("slash"):                                        # three claw-mark streaks
        s = Layer(outline=False)
        for k in range(3):
            for i in range(40):
                tt = i / 39
                x = 33 + k * 3.2 + 4 * tt + 3 * tt * tt + lean
                y = 2 - k * 0.6 + 19 * tt
                col = (252, 248, 238) if 0.15 < tt < 0.8 else (176, 172, 164)
                s.set(x, y, col)
        L.append(s)
    return L


BLEMMYES = dict(
    fn=blemmyes, size=(46, 44), off=(2, 5),
    walk=[dict(), dict(rl=(1, -2), ll=(-1, 0), bob=-1, sway=-1, far=[(22, 9), (27, 13.5), (31, 13)]),
          dict(), dict(ll=(1, -2), rl=(-1, 0), bob=-1, sway=1, far=[(22, 9), (27, 11.5), (31, 11)])],
    attack=[dict(far=[(22, 9), (25, 4), (23, 1)], far_ang=100, mouth=1.0, lean=-1),   # arm raised back
            dict(far=[(22, 9), (27, 4), (32, 3)], far_ang=20, mouth=2.4),             # swinging over
            dict(far=[(22, 9), (28, 14), (33, 19)], far_ang=-55, mouth=2.8, lean=2,     # slash down
                 rl=(1, 0), slash=True),
            dict(far=[(22, 9), (27, 13), (31, 13)], far_ang=-10, mouth=1.6, lean=1)],  # recover
)


# ======================================================================
# MANTICORE
# ======================================================================
def manticore(p):
    FUR_L, FUR, FUR_D = (184, 146, 86), (148, 110, 60), (98, 70, 40)
    MANE, MANE_D, MANE_L = (82, 50, 34), (52, 30, 22), (118, 76, 48)
    FACE_L, FACE, FACE_D = (226, 196, 168), (198, 162, 134), (150, 114, 94)
    BEARD, BEARD_D = (70, 46, 34), (44, 28, 22)
    EYE, MAW, TOOTH = (238, 236, 220), (40, 6, 14), (232, 222, 190)
    SPIKE, SPIKE_D = (210, 200, 176), (140, 130, 110)
    CLAW = (226, 216, 196)
    u = p.get("bob", 0)
    nb, nf = p.get("nb", (0, 0)), p.get("nf", (0, 0))       # near back / near front foot
    fb, ff = p.get("fb", (0, 0)), p.get("ff", (0, 0))       # far back / far front foot
    tail = p.get("tail", [(11, 19), (6, 15), (4, 9), (6, 4)])
    mo = p.get("mouth", 0)
    L = []

    tl = Layer(); tl.stroke([(x, y + u) for x, y in tail], 1.3, 1.0, FUR_D)
    tail_layers = [tl]
    bx, by = tail[-1][0], tail[-1][1] + u
    sp = Layer()
    for i in range(10):
        ang = math.radians(i * 36 + 10)
        for r in range(1, 5):
            sp.set(bx + r * math.cos(ang), by - r * math.sin(ang) + 0.5, SPIKE if r < 4 else SPIKE_D)
    sp.ellipse(bx, by + 0.5, 1.6, 1.6, SPIKE_D)
    tail_layers.append(sp)
    if not p.get("tail_front"):
        L += tail_layers

    for (top, foot) in (((17, 21), fb), ((32, 21), ff)):
        lg = Layer()
        fx, fy = top[0] - 1 + foot[0], 30 + foot[1]
        lg.stroke([(top[0], top[1] + u), ((top[0] + fx) / 2, (top[1] + u + fy) / 2 + 0.5), (fx, fy)], 1.9, 1.2, FUR_D)
        lg.ellipse(fx + 0.8, fy + 0.8, 1.8, 1.0, FUR_D)
        L.append(lg)

    b = Layer()
    b.ellipse(14.5, 18 + u, 6.2, 6.0, FUR)
    b.ellipse(29, 17.5 + u, 7.2, 6.6, FUR)
    b.ellipse(22, 17 + u, 12, 4.6, FUR)
    feet = []
    for (top, foot, base) in (((14, 20), nb, (12, 30)), ((29, 20), nf, (29.5, 30))):
        fx, fy = base[0] + foot[0], base[1] + foot[1]
        b.stroke([(top[0], top[1] + u), ((top[0] + fx) / 2, (top[1] + u + fy) / 2 + 0.5), (fx, fy)], 2.6 if top[0] == 14 else 2.4, 1.4, FUR)
        b.ellipse(fx + 0.8, fy + 0.8, 2.3, 1.1, FUR)
        feet.append((fx + 0.8, fy + 0.8))
    shape = set(b.p)

    def run(x, y, dx, dy):
        n = 0
        while (x + dx * (n + 1), y + dy * (n + 1)) in shape and n < 4:
            n += 1
        return n
    for (x, y) in shape:
        up_, dn, lf, rt = run(x, y, 0, -1), run(x, y, 0, 1), run(x, y, -1, 0), run(x, y, 1, 0)
        c = FUR
        if up_ <= 1 or (lf == 0 and y >= 23 + u):
            c = FUR_L
        if dn == 0 or (rt == 0 and y >= 23 + u) or (dn == 1 and 17 <= x <= 25):
            c = FUR_D
        b.p[(x, y)] = c
    RIB = (126, 92, 52)
    for x in (21, 23, 25):
        for y in (17, 18, 19):
            q = (x + (y - 17) // 2, y + u)
            if q in shape:
                b.p[q] = RIB
    for (fx, fy) in feet:
        b.set(fx + 1, round(fy), CLAW); b.set(fx + 2, round(fy), CLAW)
    L.append(b)

    mn = Layer(); mn.ellipse(37, 15, 7.5, 9.5, MANE)
    rnd = random.Random(2)
    for i in range(16):
        ang = math.radians(i * 22.5)
        x = 37 + 8.5 * math.cos(ang); y = 15 - 10.3 * math.sin(ang)
        if x < 42 or abs(math.sin(ang)) > 0.6:
            mn.set(x, y, MANE_D if i % 2 else MANE)
    for q in list(mn.p):
        if rnd.random() < 0.25:
            mn.p[q] = MANE_D if rnd.random() < 0.6 else MANE_L
    L.append(mn.shifted(0, u))

    f = Layer(); f.shaded_ellipse(41, 13.5, 4.6, 5.6, FACE_L, FACE, FACE_D)
    f.rect(38, 11, 44, 11, FACE_D)
    f.rect(38, 12, 39, 12, EYE); f.rect(42, 12, 43, 12, EYE)
    f.set(39, 12, K); f.set(42, 12, K)
    if mo >= 2:                                            # eyes bulge when it shrieks
        f.set(38, 11, EYE); f.set(43, 11, EYE)
    f.set(41, 13, FACE_D); f.set(41, 14, FACE_D)
    if mo == 0:
        for x in range(37, 46):
            f.set(x, 16, TOOTH if x % 2 else MAW)
            f.set(x, 17, TOOTH if x % 2 == 0 else MAW)
        f.set(37, 15, MAW); f.set(45, 15, MAW)
    else:
        rows = 3 if mo == 1 else 5
        for x in range(37, 46):
            for y in range(15, 15 + rows):
                f.set(x, y, MAW)
            f.set(x, 15, TOOTH if x % 2 else MAW)            # top row of teeth
            f.set(x, 14 + rows, TOOTH if x % 2 == 0 else MAW)  # bottom row
            if rows == 5 and 38 <= x <= 44:
                f.set(x, 16, TOOTH if x % 2 == 0 else MAW)     # second row behind
        f.set(36, 15, MAW); f.set(46, 15, MAW)
    L.append(f.shifted(0, u))

    bd = Layer()
    drop = 0 if mo == 0 else (1 if mo == 1 else 3)
    for y in range(18, 24):
        w = max(0, 4 - (y - 18) * 0.7)
        bd.rect(round(41 - w), y + drop, round(41 + w), y + drop, BEARD)
    bd.rect(40, 19 + drop, 40, 21 + drop, BEARD_D); bd.rect(42, 20 + drop, 42, 22 + drop, BEARD_D)
    L.append(bd.shifted(0, u))
    if p.get("tail_front"):                                # tail whips over, in front of the head
        L += tail_layers
    return L


MANTICORE = dict(
    fn=manticore, size=(62, 44), off=(4, 7),
    walk=[dict(nb=(2, 0), ff=(2, 0), nf=(-2, 0), fb=(-2, 0), tail=[(11, 19), (6, 15), (4, 9), (6, 4)]),
          dict(nf=(0, -2), fb=(0, -2), bob=-1, tail=[(11, 19), (6, 15), (5, 9), (7, 4)]),
          dict(nb=(-2, 0), ff=(-2, 0), nf=(2, 0), fb=(2, 0), tail=[(11, 19), (6, 15), (4, 9), (6, 4)]),
          dict(nb=(0, -2), ff=(0, -2), bob=-1, tail=[(11, 19), (6, 15), (3, 9), (5, 4)])],
    attack=[dict(bob=1, nb=(-1, 0), nf=(-1, 0), tail=[(11, 19), (5, 17), (1, 12), (2, 6)]),        # coil
            dict(tail=[(11, 19), (8, 10), (15, 2), (24, -2)], mouth=1),                           # raise
            dict(bob=1, nf=(2, 0), tail=[(11, 19), (16, 4), (34, -2), (49, 4), (53, 10)], mouth=2, tail_front=True),          # whip
            dict(tail=[(11, 19), (8, 12), (10, 5), (15, 1)], mouth=1)],                           # recover
)


# ======================================================================
# WITCH
# ======================================================================
def witch(p):
    CL_L, CL, CL_D, CL_DD = (128, 122, 136), (92, 86, 102), (60, 56, 70), (40, 36, 48)
    VOID, GLOW = (4, 2, 8), (196, 232, 96)
    BONE, BONE_D = (214, 206, 186), (150, 140, 124)
    bob, lean = p.get("bob", 0), p.get("lean", 0)
    seed, sl = p.get("seed", 8), p.get("sleeve", 0)
    hand = p.get("hand", "rest")
    eyes = p.get("eyes", "normal")
    U = (lean, bob)
    L = []
    rnd = random.Random(seed)

    s = Layer()
    for y in range(14, 29):
        w = 3 + (y - 14) * 0.35
        s.rect(24, y, round(24 + w + sl * (y - 14) / 14), y, CL_D)
    for x in range(24, 32 + sl):
        s.rect(x, 29, x, 29 + (x * 5 + seed) % 4, CL_D)
    L.append(s.shifted(*U))

    c = Layer()
    for y in range(12, 36):
        half = 6 + (y - 12) * 0.38
        c.rect(round(17 - half), y, round(17 + half), y, CL)
    for x in range(5, 30):
        n = rnd.choice([0, 1, 2, 3, 4, 5, 5])
        if (x + seed) % 4 == 0:
            n = 0
        c.rect(x, 36, x, 35 + n, CL if x % 3 else CL_D)
    for x0 in (11, 15, 19, 23):
        for y in range(16, 40):
            if (x0, y) in c.p and (y + x0) % 7 != 0:
                c.set(x0 + (y // 9) % 2, y, CL_D)
    c.recolor(lambda x, y: x <= 9 and y > 18, CL_L)
    c.recolor(lambda x, y: x >= 26, CL_D)
    L.append(c.shifted(*U))

    h = Layer(); h.shaded_ellipse(17, 9, 7, 8, CL_L, CL, CL_D)
    h.set(17, 0, CL); h.set(18, 1, CL); h.set(19, 1, CL)
    h.ellipse(17.5, 10.5, 3.6, 4.6, VOID)
    h.rect(14, 6, 21, 6, CL_DD)
    if eyes == "dim":
        h.set(16, 11, (110, 140, 60)); h.set(19, 12, (110, 140, 60))
    elif eyes == "bright":
        for (x, y) in [(16, 10), (17, 10), (19, 11), (20, 11)]:
            h.set(x, y, (236, 255, 170))
        h.set(16, 11, GLOW); h.set(19, 12, GLOW)
    else:
        h.set(16, 10, GLOW); h.set(19, 11, GLOW)
    L.append(h.shifted(*U))

    n = Layer()
    for y in range(14, 29):
        w = 3 + (y - 14) * 0.38
        n.rect(round(10 - w - sl * (y - 14) / 14), y, 10, y, CL)
    for x in range(3 - sl, 11):
        n.rect(x, 29, x, 29 + (x * 3 + seed) % 5, CL if x % 2 else CL_D)
    n.recolor(lambda x, y: x <= 5, CL_L)
    L.append(n.shifted(*U))

    hd = Layer()
    wrist = {"rest": (32, 23), "back": (30, 20), "reach": (36, 22)}[hand]
    ang, ln = {"rest": (-40, 5.0), "back": (70, 3.8), "reach": (0, 5.6)}[hand]
    hd.stroke([(28, 23), wrist], 0.9, 0.8, BONE_D)
    claw(hd, wrist, ang, BONE, BONE_D, length=ln, spread=34, palm=1.25)
    L.append(hd.shifted(*U))

    orb = p.get("orb")
    if orb:
        ox_, oy_, r = orb
        o = Layer(outline=False)
        o.ellipse(ox_, oy_, r + 1.2, r + 1.2, (90, 140, 40))
        o.ellipse(ox_, oy_, r, r, GLOW)
        o.ellipse(ox_ - 0.3, oy_ - 0.3, max(r - 1.1, 0.6), max(r - 1.1, 0.6), (240, 255, 200))
        for (tx, ty) in p.get("trail", []):
            o.set(tx, ty, (150, 200, 70))
        L.append(o)
    return L


WITCH = dict(
    fn=witch, size=(56, 46), off=(2, 3),
    walk=[dict(bob=0, seed=8), dict(bob=-1, seed=11, sleeve=1),
          dict(bob=-2, seed=3, sleeve=1), dict(bob=-1, seed=5)],
    attack=[dict(lean=-1, hand="back", eyes="dim", seed=8, sleeve=-1),
            dict(lean=1, hand="reach", eyes="normal", seed=11, orb=(42, 22, 1.2)),
            dict(lean=2, hand="reach", eyes="bright", seed=3, sleeve=1, orb=(43, 22, 2.6)),
            dict(lean=1, hand="rest", eyes="normal", seed=5, orb=(50, 21, 1.8),
                 trail=[(46, 22), (44, 22), (47, 21)])],
)


# ======================================================================
def frames_for(spec, poses):
    w, h = spec["size"]
    return [compose(spec["fn"](p), w, h, *spec["off"]) for p in poses]


def sheet(frames):
    w, h = frames[0].size
    s = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.paste(f, (i * w, 0))
    return s


def enlarge(img, k):
    b = Image.new("RGBA", img.size, BG + (255,))
    b.alpha_composite(img)
    return b.resize((img.width * k, img.height * k), Image.NEAREST)


def gif(frames, path, k=6, ms=150):
    big = [enlarge(f, k).convert("P", palette=Image.ADAPTIVE) for f in frames]
    big[0].save(path, save_all=True, append_images=big[1:], duration=ms, loop=0, disposal=2)


ALL = {"behemoth": BEHEMOTH, "blemmyes": BLEMMYES, "manticore": MANTICORE, "witch": WITCH}
if __name__ == "__main__":
    only = sys.argv[2:] or list(ALL)
    for name in only:
        spec = ALL[name]
        walk, atk = frames_for(spec, spec["walk"]), frames_for(spec, spec["attack"])
        sheet(walk).save(f"{OUT}/{name}_walk.png")
        sheet(atk).save(f"{OUT}/{name}_attack.png")
        gif(walk, f"{OUT}/{name}_walk.gif", ms=160)
        gif(atk, f"{OUT}/{name}_attack.gif", ms=[200, 160, 260, 200])
        # overview: walk row on top, attack row below, 6x
        w, h = walk[0].size
        ov = Image.new("RGBA", (w * 4 + 5 * 2, h * 2 + 3 * 2), BG + (255,))
        for i, f in enumerate(walk):
            ov.alpha_composite(f, (2 + i * (w + 2), 2))
        for i, f in enumerate(atk):
            ov.alpha_composite(f, (2 + i * (w + 2), h + 4))
        ov.resize((ov.width * 5, ov.height * 5), Image.NEAREST).save(f"{OUT}/{name}_overview.png")
        print(name, "frame", (w, h))
