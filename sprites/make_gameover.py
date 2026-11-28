"""Game over panel: black screen, red pixel-font "Captured." centred.

Drawn at 256x160 art pixels (glyph pixels are 3x3), scaled x6 to 1536x960.
Outputs: gameover_captured.png and gameover_captured_drip.png (with blood drips).
"""
import sys
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
W, H, S, G = 256, 160, 6, 3          # canvas, final scale, glyph pixel size

RED, RED_D, SHADOW = (196, 18, 28), (128, 8, 18), (54, 0, 6)

FONT = {  # 5 wide, 9 tall (rows 7-8 are the descender)
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###.", ".....", "....."],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####", ".....", "....."],
    "p": [".....", ".....", "####.", "#...#", "#...#", "#...#", "####.", "#....", "#...."],
    "t": ["..#..", "..#..", "#####", "..#..", "..#..", "..#.#", "...#.", ".....", "....."],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#", ".....", "....."],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#....", ".....", "....."],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###.", ".....", "....."],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####", ".....", "....."],
    ".": ["..", "..", "..", "..", "..", "##", "##", "..", ".."],
}


def render(text, drips=False):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    px = img.load()
    widths = [len(FONT[c][0]) for c in text]
    total = sum(w * G for w in widths) + G * (len(text) - 1)
    x = (W - total) // 2
    y = (H - 7 * G) // 2                       # centre on the cap height, not the descender
    cells = []
    for ch, w in zip(text, widths):
        for gy, row in enumerate(FONT[ch]):
            for gx, b in enumerate(row):
                if b == "#":
                    cells.append((x + gx * G, y + gy * G, gy))
        x += w * G + G

    def block(bx, by, c):
        for dy in range(G):
            for dx in range(G):
                if 0 <= bx + dx < W and 0 <= by + dy < H:
                    px[bx + dx, by + dy] = c
    for (bx, by, gy) in cells:                 # drop shadow first
        block(bx + 1, by + 1, SHADOW)
    for (bx, by, gy) in cells:
        block(bx, by, RED)
        # darker lower edge of each stroke for a bit of weight
        if (bx, by + G) not in {(c[0], c[1]) for c in cells}:
            for dx in range(G):
                px[bx + dx, by + G - 1] = RED_D
    if drips:                                  # blood running from the bottoms of a few strokes
        cellset = {(c[0], c[1]) for c in cells}
        bottoms = sorted({(bx, by) for (bx, by, gy) in cells
                          if (bx, by + G) not in cellset and gy in (6, 8)})
        pick = [bottoms[i] for i in range(0, len(bottoms), max(1, len(bottoms) // 7))][:7]
        lengths = [8, 14, 6, 17, 10, 7, 12]
        for i, (bx, by) in enumerate(pick):
            ln = lengths[i % len(lengths)]
            x0, y0 = bx + 1, by + G
            for k in range(ln):
                c = RED if k < ln - 3 else RED_D
                px[x0, y0 + k] = c
                if k < ln * 0.6:
                    px[x0 + 1, y0 + k] = RED_D if k > 1 else RED
            for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):   # a 2x2 drop at the end
                px[x0 + dx, y0 + ln - 1 + dy] = RED_D
    return img.resize((W * S, H * S), Image.NEAREST)


render("Captured.").save(f"{OUT}/gameover_captured.png")
render("Captured.", drips=True).save(f"{OUT}/gameover_captured_drip.png")
print("ok")
