"""The title picture: Wick's lantern above the mouth of the Great Flue, the
frozen roofs of Cindermoor behind it, and the WICKFALL logo. 256x192, 16 colours."""
import math, random
from tiles import *
from art_tiles import rect, disc, line, px
from palette import rgb
import art_sprites

#            0 black   1 white       2 night     3 dusk        4 plum        5 ember      6 gold       7 cream
TITLE_PAL = [rgb(0,0,0), rgb(3,3,3), rgb(0,0,1), rgb(1,0,1), rgb(1,0,2), rgb(3,1,0), rgb(3,2,0), rgb(3,3,2),
#            8 roof dk 9 roof md    a roof lt    b snow        c brass dk   d brass      e teal       f red
             rgb(0,0,1), rgb(0,1,1), rgb(0,1,2), rgb(2,3,3), rgb(1,1,0), rgb(2,1,0), rgb(0,2,2), rgb(2,0,0)]
# chunky letters, drawn for this game: 7x9, strokes flare like flames at the foot
L = {
 'W': "X.....X X.....X X.....X X..X..X X..X..X X.XXX.X XXX.XXX XX...XX X.....X",
 'I': "XXX.... .X..... .X..... .X..... .X..... .X..... .X..... .X..... XXX....",
 'C': "..XXXX. .XX..XX XX..... X...... X...... X...... XX..... .XX..XX ..XXXX.",
 'K': "X....XX X...XX. X..XX.. X.XX... XXX.... X.XX... X..XX.. X...XX. X....XX",
 'F': "XXXXXXX X.....X X...... X...X.. XXXXX.. X...X.. X...... X...... XX.....",
 'A': "...X... ..XXX.. ..X.X.. .XX.XX. .X...X. .XXXXX. XX...XX X.....X X.....X",
 'L': "XX..... X...... X...... X...... X...... X...... X...... X.....X XXXXXXX",
}
def logo(im, x0, y0):
    s = 4; x = x0
    for c in 'WICKFALL':
        g = L[c].split(); w = 3 if c == 'I' else 7
        for pad, col in ((2, 0), (0, None)):
            for j, r in enumerate(g):
                for i, b in enumerate(r):
                    if b == 'X':
                        for yy in range(y0 + j * s - pad, y0 + j * s + s + pad):
                            for xx in range(x + i * s - pad, x + i * s + s + pad):
                                k = (yy - y0) / (9 * s)
                                c2 = col if col is not None else (7 if k < .2 else 6 if k < .55 else 5 if k < .85 else 15)
                                if col is None and k > .5 and (xx * 7 + yy * 3) % 11 == 0: c2 = 6
                                px(im, xx, yy, c2)
        x += w * s + 4
    return x
def picture():
    im = blank(256, 192, 2); r = random.Random(12)
    for y in range(0, 110):                     # sky, banded dither
        for x in range(256):
            k = y / 110 + ((x + y * 2) % 4) * .03
            im[y][x] = 0 if k < .22 else 2 if k < .72 else 3
    for _ in range(46): px(im, r.randrange(256), r.randrange(8, 70), r.choice((1, 4, 11)))
    def roofs(base, col, lit, snow, seed, step):
        q = random.Random(seed); x = -8
        while x < 256:
            w = q.randrange(*step) // 8 * 8; h = q.randrange(10, 34); top = base - h
            rect(im, x, top, w, 192 - top, col)
            pk = w // 3
            for k in range(pk):
                a = int(k * w / 2 / pk); rect(im, x + a, top - k, w - 2 * a, 1, col)
                px(im, x + a, top - k, snow); px(im, x + a + 1, top - k, snow); px(im, x + w - a - 1, top - k, snow)
            rect(im, x + w - 10, top - pk, 4, pk, col); rect(im, x + w - 11, top - pk, 6, 2, snow)
            for wy in range(top + 6, base - 2, 9):
                for wx in range(x + 5, x + w - 6, 9): rect(im, wx, wy, 3, 4, lit if q.random() < .16 else 0)
            x += w + q.randrange(0, 2) * 4
    roofs(112, 4, 3, 11, 3, (32, 56)); roofs(130, 9, 6, 11, 8, (40, 72))
    rect(im, 0, 128, 256, 64, 0)
    rect(im, 0, 128, 256, 2, 11); rect(im, 0, 130, 256, 1, 10)     # snowy street
    for x in range(0, 256, 16): rect(im, x, 131, 15, 4, 9)
    # the mouth of the flue
    rect(im, 88, 122, 80, 16, 8)
    for x in range(88, 168, 8): rect(im, x, 124, 7, 5, 10); rect(im, x - 4 if x > 88 else x, 131, 7, 5, 9)
    rect(im, 84, 120, 88, 3, 11)
    # Wick, twice life size, on the rim, raising his wand
    hero = dict(art_sprites.HERO)['UP']; cm = {1: 1, 2: 0, 3: 10, 4: 11, 5: 6, 6: 5, 7: 15, 8: 12, 9: 13, 10: 7, 11: 9, 12: 14, 13: 7, 14: 4, 15: 5}
    for rr, c in ((30, 3), (24, 4)):
        for y in range(70, 120):
            for x in range(90, 170):
                if math.hypot(x - 127, (y - 84)) < rr and im[y][x] in (2, 3, 9, 4) and (x + y) % 2: im[y][x] = c
    for y in range(8, 32):
        for x in range(16):
            c = hero[y][x]
            if c: rect(im, 112 + x * 2, 72 + (y - 8) * 2, 2, 2, cm[c])
    disc(im, 137, 92, 3.4, 5); disc(im, 137, 92, 2, 7)
    logo(im, 14, 22)
    return im
def build():
    """-> (tiles, 32x24 name table): tiles 1..95 are kept for the font"""
    im = picture(); pool = TilePool('title', list(range(FONT_TILES, 448)))
    nt = [pool.tile(sub(im, x, y, 8, 8)) for y in range(0, 192, 8) for x in range(0, 256, 8)]
    return pool, nt
