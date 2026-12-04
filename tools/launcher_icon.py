"""Draw the launcher icon (32x32 pixel art, saved at 128x128): a rocket lifting off a starry screen, '>_' prompt.
Usage: py launcher_icon.py <out.png>"""
import sys
from PIL import Image

PAL = {'.': (0, 0, 0, 0), 'K': (57, 255, 20, 255), 'B': (22, 14, 48, 255), 'S': (255, 255, 200, 255),
       'W': (240, 240, 250, 255), 'D': (160, 165, 190, 255), 'R': (230, 40, 60, 255), 'L': (60, 170, 255, 255),
       'O': (255, 140, 0, 255), 'Y': (255, 230, 60, 255), 'G': (57, 255, 20, 255)}
N = 32
px = [['B'] * N for _ in range(N)]

# Rounded frame: transparent corners, 1-px green border.
for y in range(N):
    for x in range(N):
        dx, dy = min(x, N - 1 - x), min(y, N - 1 - y)
        if dx + dy < 3:
            px[y][x] = '.'
        elif dx == 0 or dy == 0 or dx + dy == 3:
            px[y][x] = 'K'

ROCKET = [
    "....RR....",
    "...RRRR...",
    "..RRWWRR..",
    "..WWWWWD..",
    "..WWLLWD..",
    "..WLLLLD..",
    "..WLLLLD..",
    "..WWLLWD..",
    "..WWWWWD..",
    "..WWWWWD..",
    ".RWWWWWDR.",
    "RRWWWWWDRR",
    "RR.WWWD.RR",
    "R..OYYO..R",
    "...OYYO...",
    "....OO....",
    "....O.....",
]
for j, row in enumerate(ROCKET):
    for i, c in enumerate(row):
        if c != '.':
            px[4 + j][14 + i] = c

for x, y in ((5, 5), (9, 11), (26, 7), (6, 17), (27, 15), (11, 3), (22, 24), (28, 22)):
    px[y][x] = 'S'

PROMPT = ["G....", ".G...", "..G..", ".G...", "G.GGG"]  # >_
for j, row in enumerate(PROMPT):
    for i, c in enumerate(row):
        if c != '.':
            px[22 + j][4 + i] = c

im = Image.new('RGBA', (N, N))
im.putdata([PAL[c] for row in px for c in row])
im.resize((128, 128), Image.NEAREST).save(sys.argv[1])
