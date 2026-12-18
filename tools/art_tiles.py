"""Background art: six zone tilesets (procedural), special blocks, item icons.

A zone tileset is a dict:
  tex    32x32 solid texture           (drawn with the zone colours 8..11)
  trim   function(im, mask) that dresses the exposed edges of a 16x16 block
  bg     32x32 wall pattern behind the action (12, 13)
  sets   two 32x32 set pieces hung on the wall here and there
  floor  two 16x16 ornaments for the ground     ceil   two for ceilings
  misc   one 16x16 wall ornament                plat   one-way platform
"""
import math, random
from tiles import *

# ------------------------------------------------------------------ brushes
def px(im, x, y, c):
    if 0 <= y < len(im) and 0 <= x < len(im[0]): im[y][x] = c
def rect(im, x, y, w, h, c):
    for j in range(y, y + h):
        for i in range(x, x + w): px(im, i, j, c)
def frame(im, x, y, w, h, c):
    rect(im, x, y, w, 1, c); rect(im, x, y + h - 1, w, 1, c); rect(im, x, y, 1, h, c); rect(im, x + w - 1, y, 1, h, c)
def disc(im, cx, cy, r, c, r0=-1):
    for y in range(len(im)):
        for x in range(len(im[0])):
            d = math.hypot(x - cx, y - cy)
            if r0 < d <= r: im[y][x] = c
def line(im, x0, y0, x1, y1, c, w=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
    for k in range(n + 1):
        x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
        for a in range(w): px(im, x + a, y, c)
def gear(im, cx, cy, r, teeth, c, hi, lo, phase=0.0):
    for y in range(len(im)):
        for x in range(len(im[0])):
            d = math.hypot(x - cx, y - cy); a = math.atan2(y - cy, x - cx) + phase
            rr = r if math.cos(a * teeth) > 0 else r - 2.4
            if d <= rr:
                im[y][x] = hi if d > rr - 1.2 and (y - cy) < (x - cx) * .3 else lo if d > rr - 1.2 else c
            if r * .42 < d <= r * .58: im[y][x] = lo
            if d <= r * .2: im[y][x] = 0
def t32(c=0): return blank(32, 32, c)

# ------------------------------------------------------------------ edges
U, D, LF, RT = 1, 2, 4, 8                      # exposure mask bits
def sides(im, mask, dark=8, light=10):
    if mask & LF:
        for y in range(16): im[y][0] = 0; im[y][1] = light if y % 8 else dark
    if mask & RT:
        for y in range(16): im[y][15] = 0; im[y][14] = dark
    if mask & D:
        for x in range(16): im[15][x] = 0; im[14][x] = dark
    if mask & D and mask & LF: im[14][1] = 0
    if mask & D and mask & RT: im[14][14] = 0

ZONE = {}

# ================================================================== G gutters: mossy brick
def g_tex():
    im = t32(9)
    for y in range(32):
        row = y // 8
        for x in range(32):
            bx = (x + (8 if row % 2 else 0)) % 16
            if y % 8 == 7 or bx == 15: im[y][x] = 8
            elif y % 8 == 0 or bx == 0: im[y][x] = 10 if (x * 3 + row * 5) % 7 else 9
            elif y % 8 == 6: im[y][x] = 8 if (x + y) % 2 else 9
    for (x, y) in ((3, 3), (20, 12), (21, 12), (12, 19), (27, 27), (6, 28)): im[y][x] = 8
    rect(im, 17, 17, 14, 6, 8); rect(im, 18, 18, 12, 4, 9)       # one sunken brick
    return im
def g_trim(im, m):
    if m & U:
        for x in range(16):
            h = (3, 4, 3, 2, 3, 5, 4, 3)[x % 8]
            for y in range(h): im[y][x] = 11
            im[0][x] = 5 if x % 4 == 1 else 11; im[h][x] = 8
    sides(im, m)
def g_bg():
    im = t32(0)
    for y in range(32):
        for x in range(32):
            if y % 8 == 7 or (x + (8 if (y // 8) % 2 else 0)) % 16 == 15: im[y][x] = 12
    for (x, y) in ((4, 3), (5, 3), (22, 11), (13, 20), (14, 20), (27, 28)): im[y][x] = 12
    return im
def g_pipe(im):                                 # a wide drain with a grille
    disc(im, 15.5, 15.5, 13, 8); disc(im, 15.5, 15.5, 11.5, 13); disc(im, 15.5, 15.5, 9.5, 0)
    for x in (9, 13, 17, 21): line(im, x, 7, x, 24, 8)
    for a in range(0, 360, 45): px(im, round(15.5 + 12 * math.cos(math.radians(a))), round(15.5 + 12 * math.sin(math.radians(a))), 10)
    for x in (12, 13, 18): rect(im, x, 26, 1, 6, 11)
def g_arch(im):                                 # a bricked-up arch
    for y in range(32):
        for x in range(4, 28):
            d = math.hypot(x - 15.5, y - 14)
            if y >= 14 or d < 12:
                edge = (x in (4, 5, 26, 27)) if y >= 14 else d > 10
                im[y][x] = 13 if edge else (12 if (y % 6 == 0 or (x + y // 6 * 4) % 8 == 0) else 0)
def g_floor0(im):                               # toadstools
    rect(im, 4, 10, 2, 6, 3); rect(im, 2, 8, 6, 2, 4); rect(im, 3, 7, 4, 1, 4); px(im, 4, 8, 1); px(im, 6, 9, 1)
    rect(im, 11, 13, 1, 3, 3); rect(im, 10, 11, 3, 2, 4)
def g_floor1(im):                               # reeds
    for x, h in ((2, 8), (5, 12), (8, 7), (11, 10), (13, 5)):
        line(im, x, 15, x + (x % 2), 15 - h, 11); px(im, x + (x % 2), 15 - h, 5)
def g_ceil0(im):                                # roots
    for x, h in ((3, 11), (6, 7), (10, 13), (13, 6)): line(im, x, 0, x - 1, h, 11 if x % 2 else 8)
def g_ceil1(im):                                # rusty pipe stub, dripping
    rect(im, 5, 0, 6, 5, 8); rect(im, 4, 5, 8, 2, 9); rect(im, 5, 1, 1, 4, 10); px(im, 7, 9, 15); px(im, 7, 10, 15); px(im, 8, 13, 14)
def g_misc(im): frame(im, 3, 3, 10, 9, 13); [line(im, 5, y, 10, y, 13) for y in (5, 7, 9)]
def g_plat(im):
    rect(im, 0, 0, 16, 2, 10); rect(im, 0, 2, 16, 2, 9); rect(im, 0, 4, 16, 1, 8)
    for x in range(0, 16, 4): px(im, x, 1, 8); px(im, x + 2, 5, 8)
    rect(im, 2, 5, 2, 3, 8); rect(im, 12, 5, 2, 3, 8)

# ================================================================== K clockworks: brass plate
def k_tex():
    im = t32(9)
    for oy in (0, 16):
        for ox in (0, 16):
            rect(im, ox, oy, 16, 1, 10); rect(im, ox, oy, 1, 16, 10); rect(im, ox, oy + 15, 16, 1, 8); rect(im, ox + 15, oy, 1, 16, 8)
            for (x, y) in ((2, 2), (12, 2), (2, 12), (12, 12)): px(im, ox + x, oy + y, 11); px(im, ox + x + 1, oy + y + 1, 8)
    disc(im, 24, 8, 4.2, 8); disc(im, 24, 8, 3, 9); px(im, 24, 8, 0); px(im, 23, 8, 0)
    for y in (21, 24, 27): rect(im, 4, y, 8, 1, 8); rect(im, 4, y + 1, 8, 1, 10)
    return im
def k_trim(im, m):
    if m & U:
        rect(im, 0, 0, 16, 1, 11); rect(im, 0, 1, 16, 2, 10); rect(im, 0, 3, 16, 1, 8)
        for x in range(1, 16, 4): rect(im, x, 1, 2, 2, 9)
    sides(im, m, 8, 11)
def k_bg():
    im = t32(0)
    g = t32(0); gear(g, 8, 8, 8, 8, 12, 12, 12); gear(g, 24, 23, 7, 7, 12, 12, 12, .4)
    for y in range(32):
        for x in range(32):
            if g[y][x]: im[y][x] = 12
    return im
def k_gear(im): gear(im, 15.5, 15.5, 15, 10, 13, 9, 8); line(im, 15, 6, 15, 11, 9, 2); line(im, 15, 21, 15, 26, 9, 2)
def k_clock(im):
    disc(im, 15.5, 15.5, 14, 9); disc(im, 15.5, 15.5, 12, 10); disc(im, 15.5, 15.5, 11, 12)
    for a in range(0, 360, 30): px(im, round(15.5 + 9 * math.cos(math.radians(a))), round(15.5 + 9 * math.sin(math.radians(a))), 11)
    line(im, 15, 16, 15, 8, 11); line(im, 15, 16, 21, 19, 11); px(im, 15, 16, 1)
def k_floor0(im):                               # crank lever
    rect(im, 3, 12, 9, 4, 8); rect(im, 4, 12, 7, 1, 10); line(im, 7, 12, 11, 4, 3, 2); disc(im, 12, 3, 1.6, 4)
def k_floor1(im):                               # spring coil
    for y in range(6, 15, 3): line(im, 4, y, 11, y + 1, 10); line(im, 11, y + 1, 4, y + 3, 8)
    rect(im, 3, 15, 10, 1, 9); rect(im, 4, 4, 8, 1, 11)
def k_ceil0(im):                                # pendulum
    line(im, 8, 0, 8, 9, 8); disc(im, 8, 11.5, 3.3, 9); px(im, 7, 10, 11); px(im, 7, 11, 11)
def k_ceil1(im):                                # chain + hook
    for y in range(0, 10, 3): frame(im, 6, y, 3, 4, 8 if y % 2 else 9)
    line(im, 7, 10, 7, 12, 9); px(im, 8, 13, 9); px(im, 9, 13, 9); px(im, 10, 12, 9)
def k_misc(im): disc(im, 8, 8, 5, 8); disc(im, 8, 8, 3.6, 0); line(im, 8, 8, 10, 5, 4); px(im, 5, 8, 3); px(im, 11, 8, 3)
def k_plat(im):
    rect(im, 0, 0, 16, 1, 11); rect(im, 0, 1, 16, 2, 9); rect(im, 0, 3, 16, 1, 8)
    for x in range(0, 16, 4): line(im, x, 4, x + 2, 6, 9); line(im, x + 2, 6, x + 4, 4, 8)

# ================================================================== J glasshouse: garden stone
def j_tex():
    im = t32(8); rng = random.Random(5)
    for (cx, cy, rx, ry) in ((6, 5, 7, 5), (22, 6, 9, 6), (14, 16, 9, 5), (30, 18, 7, 6), (5, 26, 8, 5.5), (22, 27, 8, 5)):
        for y in range(32):
            for x in range(32):
                dx = (x - cx + 16) % 32 - 16; dy = (y - cy + 16) % 32 - 16
                d = (dx / rx) ** 2 + (dy / ry) ** 2
                if d < .95: im[y][x] = 10 if d > .5 and dx + dy < -2 else 9
    for _ in range(14): im[rng.randrange(32)][rng.randrange(32)] = 8
    return im
def j_trim(im, m):
    if m & U:
        for x in range(16):
            h = (4, 3, 5, 4, 3, 6, 4, 3)[x % 8]
            for y in range(h): im[y][x] = 11 if y < h - 2 else 7
            im[h][x] = 8
        px(im, 3, 0, 5); px(im, 11, 1, 1)
    if m & D:
        for x in (1, 4, 9, 12): im[13][x] = 7
    sides(im, m)
def j_bg():
    im = t32(0)
    for k in range(32):
        im[k][0] = 12; im[k][16] = 12; im[0][k] = 12
        if k < 16: px(im, k, 16 - k, 12); px(im, 31 - k, 16 - k, 12)
    for (x, y) in ((5, 22), (6, 23), (7, 22), (22, 25), (23, 26), (24, 25)): im[y][x] = 12
    return im
def j_window(im):                               # tall arched pane, vines inside
    for y in range(32):
        for x in range(3, 29):
            d = math.hypot(x - 15.5, y - 14)
            if y >= 14 or d < 13:
                im[y][x] = 13 if ((x < 5 or x > 26) if y >= 14 else d > 11) or x in (15, 16) or y in (14, 24) else 12
    for k in range(26): px(im, round(8 + 3 * math.sin(k / 3)), 31 - k, 7); px(im, round(22 + 2 * math.sin(k / 4)), 31 - k // 2, 7)
def j_bloom(im):                                # a huge flower
    line(im, 15, 18, 13, 31, 7, 2)
    for a in range(0, 360, 60):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        disc(im, 15.5 + 7 * c, 12 + 7 * s, 4.6, 8); disc(im, 15.5 + 7 * c - .6, 12 + 7 * s - .6, 3.2, 9)
    disc(im, 15.5, 12, 3.6, 5); px(im, 14, 11, 1)
    for x in range(5): px(im, 8 + x, 28 - x // 2, 7); px(im, 8 + x, 27 - x // 2, 11)
def j_floor0(im):
    for x, h, c in ((3, 8, 4), (8, 11, 5), (12, 7, 1)):
        line(im, x, 15, x, 16 - h, 7); disc(im, x, 15 - h, 1.6, c); px(im, x, 15 - h, 5 if c != 5 else 4); px(im, x + 1, 13, 11); px(im, x + 2, 12, 11)
def j_floor1(im):
    for a in (-70, -45, -20, 20, 45, 70):
        line(im, 8, 15, 8 + 9 * math.sin(math.radians(a)), 15 - 10 * math.cos(math.radians(a)), 11 if a % 2 else 7)
    line(im, 8, 15, 8, 4, 11)
def j_ceil0(im):
    for x, h in ((2, 13), (7, 9), (12, 14)):
        for y in range(h): px(im, x + (y // 3) % 2, y, 7)
        for y in range(2, h, 4): px(im, x + 2, y, 11); px(im, x - 1, y + 2, 11)
def j_ceil1(im):                                # hanging pot
    line(im, 4, 0, 4, 7, 8); line(im, 11, 0, 11, 7, 8); rect(im, 3, 8, 10, 5, 9); rect(im, 3, 8, 10, 1, 10); rect(im, 5, 13, 6, 1, 8)
    for x in (4, 7, 10): rect(im, x, 5, 2, 3, 11)
def j_misc(im): disc(im, 8, 8, 5, 7); line(im, 4, 12, 12, 4, 11); line(im, 8, 8, 8, 4, 11); line(im, 8, 8, 12, 8, 11)
def j_plat(im):
    rect(im, 0, 0, 16, 2, 11); rect(im, 0, 2, 16, 2, 9); rect(im, 0, 4, 16, 1, 8)
    for x in (2, 7, 13): rect(im, x, 2, 1, 5, 7)

# ================================================================== C cisterns: glazed tile
def c_tex():
    im = t32(9)
    for oy in range(0, 32, 8):
        for ox in range(0, 32, 8):
            rect(im, ox, oy, 8, 1, 10); rect(im, ox, oy, 1, 8, 10); rect(im, ox, oy + 7, 8, 1, 8); rect(im, ox + 7, oy, 1, 8, 8)
            if (ox // 8 + oy // 8) % 2: rect(im, ox + 1, oy + 1, 6, 6, 8)
            else: px(im, ox + 2, oy + 2, 11)
    frame(im, 18, 18, 4, 4, 10); line(im, 10, 1, 13, 6, 0); line(im, 13, 6, 11, 9, 0)
    return im
def c_trim(im, m):
    if m & U:
        rect(im, 0, 0, 16, 2, 11); rect(im, 0, 2, 16, 1, 10)
        for x in range(0, 16, 8): rect(im, x + 1, 2, 3, 1, 1); px(im, x + 6, 3, 11)
    if m & D:
        for x, h in ((2, 3), (6, 2), (10, 3), (14, 2)): rect(im, x, 14 - h, 1, h, 11)
    sides(im, m, 8, 11)
def c_bg():
    im = t32(0)
    for x in (4, 20): rect(im, x, 0, 1, 32, 12); rect(im, x + 7, 0, 1, 32, 12); rect(im, x + 2, 0, 1, 32, 12)
    for x in (2, 18): rect(im, x, 14, 12, 1, 12); rect(im, x, 17, 12, 1, 12)
    return im
def c_port(im):                                 # porthole on the deep
    disc(im, 15.5, 15.5, 14, 8); disc(im, 15.5, 15.5, 13, 9); disc(im, 15.5, 15.5, 10.5, 14)
    for a in range(0, 360, 45): px(im, round(15.5 + 11.8 * math.cos(math.radians(a + 20))), round(15.5 + 11.8 * math.sin(math.radians(a + 20))), 11)
    line(im, 10, 13, 14, 9, 15); line(im, 10, 16, 17, 9, 15); disc(im, 20, 20, 1.4, 15); px(im, 18, 16, 15)
def c_pipe(im):                                 # valve wheel on a main
    rect(im, 12, 0, 8, 32, 8); rect(im, 13, 0, 2, 32, 13); rect(im, 10, 3, 12, 3, 9); rect(im, 10, 26, 12, 3, 9)
    disc(im, 15.5, 15.5, 8, 4, 5.6); line(im, 9, 15, 22, 15, 4); line(im, 15, 9, 15, 22, 4); disc(im, 15.5, 15.5, 1.8, 1)
def c_floor0(im):
    for x, h in ((3, 7), (7, 11), (12, 6)):
        for k in range(h): rect(im, x - (h - k) // 5, 15 - k, 1 + (h - k) // 3, 1, 11 if k % 3 else 10)
def c_floor1(im): rect(im, 4, 7, 8, 9, 8); rect(im, 5, 8, 6, 7, 9); rect(im, 3, 6, 10, 2, 10); rect(im, 6, 4, 4, 2, 14); px(im, 7, 3, 15); px(im, 9, 4, 15)
def c_ceil0(im):
    for x, h in ((2, 8), (5, 12), (9, 6), (13, 10)):
        for k in range(h): rect(im, x - (h - k) // 6, k, 1 + (h - k) // 4, 1, 1 if k < 1 else 11 if k % 4 else 10)
def c_ceil1(im): rect(im, 2, 0, 12, 4, 8); rect(im, 2, 0, 12, 1, 10); [line(im, x, 4, x, 6 + x % 3, 15) for x in (4, 7, 10)]; px(im, 7, 12, 14)
def c_misc(im): frame(im, 2, 5, 12, 7, 13); rect(im, 4, 7, 5, 1, 13); rect(im, 4, 9, 8, 1, 13)
def c_plat(im):
    rect(im, 0, 0, 16, 1, 1); rect(im, 0, 1, 16, 2, 10); rect(im, 0, 3, 16, 1, 8)
    for x in range(1, 16, 5): rect(im, x, 4, 1, 3, 11)

# ================================================================== F foundry: girders
def f_tex():
    im = t32(9)
    for oy in (0, 16):
        rect(im, 0, oy, 32, 2, 10); rect(im, 0, oy + 2, 32, 1, 2); rect(im, 0, oy + 14, 32, 1, 2); rect(im, 0, oy + 15, 32, 1, 8)
        for x in range(2, 32, 8): px(im, x, oy + 1, 8); px(im, x + 1, oy + 1, 1)
    for ox in (0, 16):
        line(im, ox + 1, 4, ox + 13, 13, 8, 2); line(im, ox + 13, 4, ox + 1, 13, 8, 2)
    rect(im, 3, 20, 26, 9, 8); rect(im, 4, 21, 24, 7, 2)
    for x in range(5, 28, 4): rect(im, x, 22, 2, 5, 8)
    return im
def f_trim(im, m):
    if m & U:
        rect(im, 0, 0, 16, 1, 10); rect(im, 0, 1, 16, 1, 1 if False else 10)
        for x in range(16):
            if (x // 4) % 2: rect(im, x, 1, 1, 2, 5)
            else: rect(im, x, 1, 1, 2, 2)
        rect(im, 0, 3, 16, 1, 8)
    if m & D: rect(im, 0, 12, 16, 1, 11)
    sides(im, m, 8, 10)
def f_bg():
    im = t32(0)
    for y in range(0, 32, 16): rect(im, 0, y, 32, 1, 12)
    for x in (7, 23):
        for y in range(1, 32, 4): frame(im, x, y, 2, 3, 12)
    for x in range(12, 20, 2): rect(im, x, 4, 1, 9, 12)
    return im
def f_mouth(im):                                # a furnace mouth, banked low
    rect(im, 3, 3, 26, 28, 8); frame(im, 3, 3, 26, 28, 2); rect(im, 7, 10, 18, 16, 0)
    for x in range(7, 25):
        h = 3 + int(3 * abs(math.sin(x * 1.1))); rect(im, x, 26 - h, 1, h, 11 if x % 3 else 5)
    for x in (10, 15, 20): rect(im, x, 10, 1, 16, 2)
    for x in (6, 15, 24): px(im, x, 6, 10)
    rect(im, 5, 28, 22, 1, 2)
def f_gauge(im):
    for cx, cy in ((9, 10), (22, 10)): disc(im, cx, cy, 6.5, 2); disc(im, cx, cy, 5, 10); line(im, cx, cy, cx + 3, cy - 3, 4); px(im, cx, cy, 0)
    rect(im, 4, 20, 24, 4, 8); rect(im, 4, 20, 24, 1, 2); rect(im, 8, 16, 2, 4, 2); rect(im, 21, 16, 2, 4, 2); rect(im, 14, 24, 4, 8, 8)
def f_floor0(im): rect(im, 3, 9, 10, 7, 2); rect(im, 3, 9, 10, 1, 10); rect(im, 3, 12, 10, 1, 10); rect(im, 5, 7, 6, 2, 11); px(im, 7, 6, 5)
def f_floor1(im):                               # slag heap with embers
    for x in range(16):
        h = int(6 * math.sin(x / 16 * math.pi)) + 1; rect(im, x, 16 - h, 1, h, 2 if (x * 7) % 5 else 8)
    for (x, y) in ((4, 13), (8, 11), (11, 13)): px(im, x, y, 11); px(im, x + 1, y, 5)
def f_ceil0(im):
    for y in range(0, 14, 4): frame(im, 4, y, 3, 4, 2); frame(im, 10, y, 3, 4, 2)
    rect(im, 3, 13, 11, 2, 10)
def f_ceil1(im): rect(im, 4, 0, 8, 6, 2); rect(im, 3, 6, 10, 2, 9); rect(im, 5, 8, 6, 1, 11); rect(im, 6, 9, 4, 1, 5)
def f_misc(im): rect(im, 2, 6, 12, 5, 8); [rect(im, x, 7, 1, 3, 11) for x in (4, 6, 9, 11)]
def f_plat(im):
    rect(im, 0, 0, 16, 1, 10); rect(im, 0, 1, 16, 1, 9); rect(im, 0, 2, 16, 1, 2)
    for x in range(16):
        if x % 3: px(im, x, 3, 2); px(im, x, 4, 8)

# ================================================================== N nightwell: wax and scale
def n_tex():
    im = t32(8)
    for row in range(-1, 5):
        for col in range(-1, 5):
            cx, cy = col * 8 + (4 if row % 2 else 0), row * 8
            for y in range(32):
                for x in range(32):
                    dx = (x - cx + 16) % 32 - 16; dy = y - cy
                    d = math.hypot(dx, dy * .9)
                    if 0 <= dy < 9 and d < 5.2: im[y][x] = 10 if d > 4.1 and dx < 0 else 8 if d > 4.1 else 9
    for (x, y) in ((8, 10), (9, 10), (24, 26), (25, 26)): im[y][x] = 11
    return im
def n_trim(im, m):
    if m & U:
        for x in range(16):
            h = (2, 3, 6, 3, 2, 2, 5, 3)[x % 8]
            for y in range(h): im[y][x] = 11 if y < h - 1 else 10
            im[h][x] = 8
        rect(im, 0, 0, 16, 1, 1)
    sides(im, m, 0, 10)
def n_bg():
    im = t32(0)
    for y in range(32):
        for x in range(32):
            v = math.sin(x * math.pi / 8) * 3 + y
            if int(v) % 16 == 0: im[y][x] = 12
    for (x, y) in ((5, 7), (27, 21), (14, 27)): im[y][x] = 13
    return im
def n_eye(im):                                  # an unlit watching sigil
    for y in range(32):
        for x in range(32):
            e = abs(x - 15.5) / 15 + (abs(y - 15.5) / 10) ** 2
            if e < 1: im[y][x] = 13 if e > .72 else 12
    disc(im, 15.5, 15.5, 5.5, 9); disc(im, 15.5, 15.5, 3.5, 0); px(im, 14, 13, 11)
    for a in (-60, -30, 0, 30, 60): line(im, 15.5 + 11 * math.sin(math.radians(a)), 15.5 - 10 * math.cos(math.radians(a)), 15.5 + 14 * math.sin(math.radians(a)), 15.5 - 14 * math.cos(math.radians(a)), 13)
def n_candles(im):                              # snuffed candles on a shelf
    rect(im, 3, 26, 26, 3, 8); rect(im, 3, 26, 26, 1, 9)
    for x, h in ((5, 12), (11, 17), (17, 9), (23, 14)):
        rect(im, x, 26 - h, 4, h, 10); rect(im, x, 26 - h, 1, h, 11); rect(im, x + 3, 26 - h, 1, h, 9); px(im, x + 2, 25 - h, 2)
        px(im, x + 2, 23 - h, 13); px(im, x + 3, 21 - h, 13); px(im, x + 2, 19 - h, 12)
def n_floor0(im):
    for x, h in ((3, 7), (8, 4), (11, 9)): rect(im, x, 16 - h, 3, h, 10); rect(im, x, 16 - h, 1, h, 11); px(im, x + 1, 15 - h, 2)
def n_floor1(im):
    for a in (-60, -30, 0, 30, 60): line(im, 8, 15, 8 + 8 * math.sin(math.radians(a)), 15 - 9 * math.cos(math.radians(a)), 9); px(im, round(8 + 8 * math.sin(math.radians(a))), round(15 - 9 * math.cos(math.radians(a))), 11)
def n_ceil0(im):
    for x, h in ((2, 9), (6, 13), (10, 7), (13, 11)): line(im, x, 0, x, h, 10); px(im, x, h, 11)
def n_ceil1(im):
    for y in range(0, 12): w = 5 - y // 3; rect(im, 8 - w, y, w * 2, 1, 9 if y % 4 else 10)
    px(im, 8, 13, 11)
def n_misc(im): disc(im, 8, 8, 5, 13, 3.7); px(im, 8, 8, 10); px(im, 8, 2, 13); px(im, 8, 14, 13)
def n_plat(im):
    rect(im, 0, 0, 16, 1, 1); rect(im, 0, 1, 16, 2, 11); rect(im, 0, 3, 16, 1, 9)
    for x, h in ((2, 3), (6, 2), (10, 4), (14, 1)): rect(im, x, 4, 1, h, 10)

for z in 'GKJCFN':
    g = globals(); p = z.lower() + '_'
    ZONE[z] = dict(tex=g[p + 'tex'](), trim=g[p + 'trim'], bg=g[p + 'bg'](),
                   sets={'G': (g_pipe, g_arch), 'K': (k_gear, k_clock), 'J': (j_window, j_bloom), 'C': (c_port, c_pipe),
                         'F': (f_mouth, f_gauge), 'N': (n_eye, n_candles)}[z],
                   floor=(g[p + 'floor0'], g[p + 'floor1']), ceil=(g[p + 'ceil0'], g[p + 'ceil1']),
                   misc=g[p + 'misc'], plat=g[p + 'plat'])

# ================================================================== shared specials (colours 0-7, 14, 15)
def ladder():
    im = blank()
    for x in (2, 12): rect(im, x, 0, 2, 16, 3); rect(im, x + 1, 0, 1, 16, 2)
    for y in (2, 10): rect(im, 4, y, 8, 1, 1); rect(im, 4, y + 1, 8, 1, 2)
    return im
def spikes():                                   # broken glass
    im = blank()
    for cx, h in ((2, 9), (6, 12), (10, 8), (13, 11)):
        for k in range(h):
            w = (h - k) // 4
            for x in range(cx - w, cx + w + 1): px(im, x, 15 - k, 1 if x < cx else 3 if x == cx else 2)
    return im
def water(top):
    im = blank(c=14)
    if top:
        for x in range(16):
            h = 3 + round(1.4 * math.sin(x * math.pi / 8)); rect(im, x, 0, 1, h, 0); px(im, x, h, 1 if x % 8 < 3 else 15); px(im, x, h + 1, 15)
    for (x, y) in ((2, 9), (3, 9), (4, 9), (10, 12), (11, 12), (9, 6 if not top else 8), (14, 3 if not top else 13)): px(im, x, y, 15)
    return im
def black_water(top):                           # the deadly kind: dark, few glints
    im = blank(c=14)
    for y in range(16):
        for x in range(16):
            if (x + y) % 2 or y > 9 or not top: im[y][x] = 0 if (x * 5 + y * 3) % 7 else 14
    if top:
        for x in range(16): h = 2 + (x % 8 < 4); rect(im, x, 0, 1, h, 0); px(im, x, h, 6); px(im, x, h + 1, 14)
    else:
        for (x, y) in ((3, 4), (11, 10)): px(im, x, y, 6)
    return im
def block(base, hi, lo):
    im = blank(c=base)
    frame(im, 0, 0, 16, 16, 0); rect(im, 1, 1, 14, 1, hi); rect(im, 1, 1, 1, 14, hi); rect(im, 1, 14, 14, 1, lo); rect(im, 14, 1, 1, 14, lo)
    return im
def blk_glass():                                # B: cracked glass, any shot
    im = block(6, 1, 2); line(im, 4, 3, 8, 8, 1); line(im, 8, 8, 12, 6, 1); line(im, 8, 8, 6, 13, 1); line(im, 8, 8, 11, 12, 1); return im
def blk_wax():                                  # R: sealing wax, Arc Lance
    im = block(4, 5, 2); disc(im, 7.5, 7.5, 5, 2, 3.8); disc(im, 7.5, 7.5, 2.4, 5); return im
def blk_copper():                               # G: verdigris plate, Squibs
    im = block(7, 5, 2)
    for (x, y) in ((4, 4), (11, 4), (4, 11), (11, 11)): disc(im, x, y, 1.3, 1)
    line(im, 5, 7, 10, 7, 2); line(im, 5, 8, 10, 8, 5); return im
def blk_flint():                                # Y: flint, Flint Dash
    im = block(5, 1, 4)
    for cx in (3, 8):
        for d in range(4): rect(im, cx + d, 4 + d, 2, 1, 2); rect(im, cx + d, 11 - d, 2, 1, 2)
    return im
def blk_clinker():                              # C: clinker, Cinders
    im = block(2, 3, 0)
    for (x, y, r) in ((4, 5, 2), (10, 4, 1.6), (7, 10, 2.4), (12, 11, 1.5)): disc(im, x, y, r, 3); disc(im, x + .5, y + .5, r - .9, 4)
    return im
def door():                                     # D: Hearth door
    im = block(2, 3, 0); rect(im, 7, 1, 2, 14, 0); disc(im, 7.5, 7.5, 4.5, 5); disc(im, 7.5, 7.5, 3.2, 4); rect(im, 7, 6, 2, 4, 0); return im
def gate():                                     # I: portcullis while a boss is awake
    im = blank()
    for x in (1, 6, 11): rect(im, x, 0, 3, 16, 3); rect(im, x, 0, 1, 16, 1); rect(im, x + 2, 0, 1, 16, 2)
    for y in (3, 11): rect(im, 0, y, 16, 2, 2); rect(im, 0, y, 16, 1, 3)
    return im
def flood_gate():                               # X: opens when the Hearth is lit
    im = block(3, 1, 2); rect(im, 3, 3, 10, 10, 2)
    for y in (4, 7, 10): rect(im, 4, y, 8, 2, 4)
    return im
def vent():                                     # V: a rising draft
    im = blank()
    for x, o in ((3, 0), (8, 5), (12, 9)):
        for y in range(16):
            k = (y + o) % 16
            if k < 7: px(im, x + (1 if k in (2, 3) else 0), y, 3 if k < 4 else 2)
    return im
def vent_base():
    im = vent(); rect(im, 0, 12, 16, 4, 2); rect(im, 0, 12, 16, 1, 3); [rect(im, x, 13, 2, 2, 0) for x in (2, 7, 12)]; return im
def save_top():
    im = blank(); rect(im, 6, 0, 4, 1, 3); frame(im, 5, 1, 6, 2, 3); rect(im, 3, 3, 10, 2, 3); rect(im, 3, 4, 10, 1, 2)
    rect(im, 4, 5, 8, 8, 5); frame(im, 4, 5, 8, 8, 2); disc(im, 7.5, 9, 2.2, 4); rect(im, 7, 7, 2, 4, 1); rect(im, 3, 13, 10, 2, 3); rect(im, 6, 15, 4, 1, 2)
    return im
def save_base():
    im = blank(); rect(im, 7, 0, 2, 12, 2); rect(im, 7, 0, 1, 12, 3); rect(im, 5, 3, 6, 1, 3); rect(im, 4, 12, 8, 2, 3); rect(im, 2, 14, 12, 2, 2); rect(im, 2, 14, 12, 1, 3)
    return im
def exit_lamp():                                # E: the street lamp home
    im = save_base(); rect(im, 3, 0, 10, 2, 5); return im

# ------------------------------------------------------------------ item icons (colours 1-7)
def icon(s): return parse(s)
ITEM_ART = {}
def I(k, s): ITEM_ART[k] = icon(s)
I('EMBER', """
................
.......4........
......44........
......444.......
.....4454.......
....445544..4...
....455554.44...
...44551554.4...
...45511554.....
...45511154.....
...44511544.....
....445544......
.....4444.......
..333333333333..
...2222222222...
................
""")
I('SQUIB', """
................
..........5.....
.........515....
..........5.....
.........3......
........3.......
.....444444.....
.....411144.....
.....444444.....
.....433344.....
.....444444.....
.....411144.....
.....444444.....
.....222222.....
................
................
""")
I('PUFF', """
................
...5555555555...
...2222222222...
....44444444....
.....444444.....
....44444444....
.....444444.....
....44444444....
.....444444.....
...5555555555...
...2222222222...
.......33.......
......3333......
....1..1..1.....
...1..1....1....
................
""")
I('CINDER', """
................
................
.......22.......
.....223322.....
....23344332....
...2334554332...
...2345115432...
..233451154332..
..233445544332..
...2334443332...
...2233333322...
....22333322....
......2222......
................
................
................
""")
I('FAN', """
................
5......5......5.
.5.....5.....5..
..5...111...5...
...5.11111.5....
....3333333.....
...322222223....
...324444423....
...324444423....
...322222223....
....3333333.....
......232.......
......232.......
......333.......
................
................
""")
I('HOOKS', """
................
...33......33...
..3..3....3..3..
.1....3..3....1.
.1....3..3....1.
......3..3......
......3..3......
.....333333.....
.....344443.....
....33444433....
....34444443....
....34444443....
....33333333....
....22222222....
................
................
""")
I('COIL', """
................
.......11.......
......1551......
.......44.......
...4444444444...
...5........5...
...4444444444...
...5........5...
...4444444444...
...5........5...
...4444444444...
......3333......
......3223......
.....333333.....
.....222222.....
................
""")
I('DASH', """
................
................
.........1......
........151.....
.1111....1......
.....333........
...33.333.......
.1.3...3333.....
...333..3333....
1...33333333....
.....33333223...
..1...222222....
................
..111111111111..
................
................
""")
I('SPRING', """
................
....33333333....
....22222222....
.....1....1.....
....3......3....
.....333333.....
.....1....1.....
....3......3....
.....333333.....
.....1....1.....
....3......3....
.....333333.....
....33333333....
....22222222....
................
................
""")
I('OILSKIN', """
................
.....555555.....
....55....55....
....5.2222.5....
....5.2222.5....
...5555555555...
..555552255555..
..55.55225.555..
..55.55225..55..
..55.55555..55..
..22.55225..22..
.....55225......
....5555555.....
....5555555.....
....2222222.....
................
""")
I('LANCE', """
................
.............1..
............161.
...........161..
..........161...
.........161....
........161.....
...3...161......
...33.161.......
....3331........
....2333........
...222.33.......
..222...33......
.222............
.22.............
................
""")
I('KEY', """
................
....55555.......
...5544455......
..554...455.....
..54.444.45.....
..54.4.4.45.....
..54.444.45.....
..554...455.....
...5544455......
....55555.......
......5.........
......555.......
......5.........
......5555......
......5.........
................
""")
I('GHOST', """
................
........1.......
.......11.......
......131...1...
......131..11...
.....1331..1....
....133331.1....
...1336633131...
..133666633331..
..136611663331..
..136111166331..
..136111166331..
...1366663331...
....13333331....
......1111......
................
""")
I('TANK', """
................
......3333......
.....322223.....
....33333333....
....31444413....
...3114444113...
...3144554413...
...3145115413...
...3145115413...
...3144554413...
...3114444113...
....31444413....
....33333333....
...3222222223...
................
................
""")
I('PACK', """
................
................
....5....5......
...3....3..5....
...44..44.3.....
...44..44.44....
...44..44.44....
..222222222222..
..277777777772..
..277117711772..
..277117711772..
..277777777772..
..222222222222..
................
................
................
""")
I('HEARTH', """
.......4........
......44........
......454....4..
...4.4454...44..
...444554..444..
....455554.454..
...4455555.554..
...45555555554..
...455515555544.
...445511155554.
....455111554...
..332451115233..
..322222222223..
..333333333333..
...32......23...
..333......333..
""")
