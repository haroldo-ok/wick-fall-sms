"""Turns the carved world (world.py) into the metatile map: autotiling, decor,
spawn list, the room table and the pause-map."""
import random
import world as W
import content
from metatiles import *

rows = WORLD_ROWS
GW, GH = W.GW, W.GH
def ch(x, y): return rows[y][x] if 0 <= x < GW and 0 <= y < GH else '#'
SOLIDISH = set('#BRGYCDX')
TEXSOLID = set('#x')                          # what the stone texture joins up with
ITEM_CHARS = ''.join(it['char'] for it in content.ITEMS)
ENEMY = {e['char']: i + 1 for i, e in enumerate(content.ENEMIES)}
start, spawns = None, []
wmap = bytearray(GW * GH)
def room_of(x, y): return SCREEN_ROOM[y // W.SH][x // W.SW]
def joined(x, y): return not (0 <= x < GW and 0 <= y < GH) or rows[y][x] in TEXSOLID

plain = [[rows[y][x] in '.P' or rows[y][x] in ENEMY for x in range(GW)] for y in range(GH)]
mr = random.Random(77)
deco = {}
# big set pieces: 2x2 cells on even coordinates, in open wall, not too close together
placed = []
spots = [(x, y) for y in range(0, GH, 2) for x in range(0, GW, 2)]
mr.shuffle(spots)
for (x, y) in spots:
    if not all(plain[y + j][x + i] for j in (0, 1) for i in (0, 1)): continue
    if any(abs(x - a) < 8 and abs(y - b) < 6 for a, b in placed): continue
    if len({room_of(x + i, y + j) for i in (0, 1) for j in (0, 1)}) > 1: continue
    k = mr.randrange(2); placed.append((x, y))
    for j in (0, 1):
        for i in (0, 1): deco[x + i, y + j] = MTID[f'set{k}{j * 2 + i}']

for y in range(GH):
    for x in range(GW):
        c = rows[y][x]
        if c in ENEMY: spawns.append((x, y, ENEMY[c])); c = '.'
        if c == 'P': start = (x, y); c = '.'
        phase = (x & 1) + (y & 1) * 2
        if c == '#':
            m = (0 if joined(x, y - 1) else 1) | (0 if joined(x, y + 1) else 2) | \
                (0 if joined(x - 1, y) else 4) | (0 if joined(x + 1, y) else 8)
            mt = MTID[f'm{m}'] if m else MTID[f'in{phase}']
        elif c == 'x': mt = MTID['fake']
        elif c == '.':
            below, above = ch(x, y + 1) in '#', ch(x, y - 1) == '#'
            r = mr.random()
            if (x, y) in deco: mt = deco[x, y]
            elif below and not y & 1 and r < .34: mt = MTID[f'fl{x & 1}']
            elif above and y & 1 and r < .40: mt = MTID[f'ce{x & 1}']
            elif phase == 3 and r < .10: mt = MTID['misc']
            else: mt = MTID[f'bg{phase}']
        elif c == '-': mt = MTID['plat']
        elif c == 'H': mt = MTID['ladder']
        elif c == '^': mt = MTID['spike']
        elif c == '~': mt = MTID['water0' if ch(x, y - 1) == '~' else 'water1']
        elif c == '=': mt = MTID['deep0' if ch(x, y - 1) == '=' else 'deep1']
        elif c == 'S': mt = MTID['save']; wmap[(y - 1) * GW + x] = MTID['save1']
        elif c == 'E': mt = MTID['exit']; wmap[(y - 1) * GW + x] = MTID['exit1']
        elif c in 'BRGYCDIXWV' or c in ITEM_CHARS: mt = MTID[c]
        else: raise SystemExit(f'bad char {c!r} at {x},{y}')
        wmap[y * GW + x] = mt
assert start, 'no P (player start) in the world'
spawns.sort(key=lambda s: (room_of(s[0], s[1]), s))        # grouped by room: world.c walks one room's slice
assert len(spawns) <= 255

# ===================================================================== rooms
rooms = []                                                  # sx, sy, w, h, zone, first spawn, spawn count
for i, r in enumerate(W.ROOMS):
    mine = [k for k, s in enumerate(spawns) if room_of(s[0], s[1]) == i]
    rooms.append((r.sx, r.sy, r.w, r.h, ZONES.index(r.zone), mine[0] if mine else 0, len(mine)))
room_grid = [SCREEN_ROOM[y][x] for y in range(W.GY) for x in range(W.GX)]

# ===================================================================== pause map: 2x2 characters per screen
def passable(c): return c not in '#'
def edge_open(sx, sy, qx, qy, d):
    """is the outer edge `d` of quadrant (qx, qy) of a screen open? (same room, or a door there)"""
    nx, ny = sx + (d == 2) - (d == 8), sy + (d == 4) - (d == 1)
    if not (0 <= nx < W.GX and 0 <= ny < W.GY): return False
    if SCREEN_ROOM[sy][sx] == SCREEN_ROOM[ny][nx]: return True
    x0, y0 = sx * W.SW, sy * W.SH
    if d in (2, 8):
        a, b = (x0 + W.SW - 1, x0 + W.SW) if d == 2 else (x0, x0 - 1)
        ys = range(y0 + qy * 6, y0 + qy * 6 + 6)
        return any(passable(rows[y][a]) and passable(rows[y][b]) for y in ys)
    a, b = (y0 + W.SH - 1, y0 + W.SH) if d == 4 else (y0, y0 - 1)
    return any(passable(rows[a][x]) and passable(rows[b][x]) for x in range(x0 + qx * 8, x0 + qx * 8 + 8))
map_quads = []
for my in range(W.GY * 2):
    for mx in range(W.GX * 2):
        sx, sy, qx, qy = mx // 2, my // 2, mx & 1, my & 1
        cells = [rows[y][x] for y in range(sy * 12 + qy * 6, sy * 12 + qy * 6 + 6) for x in range(sx * 16 + qx * 8, sx * 16 + qx * 8 + 8)]
        if 'S' in cells: map_quads.append(16); continue
        m = (1 if qy or edge_open(sx, sy, qx, qy, 1) else 0) | (4 if not qy or edge_open(sx, sy, qx, qy, 4) else 0)
        m |= (2 if not qx or edge_open(sx, sy, qx, qy, 2) else 0) | (8 if qx or edge_open(sx, sy, qx, qy, 8) else 0)
        map_quads.append(m)
