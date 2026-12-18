"""WICKFALL world: 8 x 10 screens of 16 x 12 cells, carved into ROOMS.

A room is a rectangle of whole screens. The camera never leaves the room Wick
is in; walking through a doorway scrolls to the next room (or fades, when the
next room belongs to another zone and needs its own tileset).

Rooms are drawn with a few carving tools instead of raw ASCII:
    r = room(name, sx, sy, w, h, zone)    solid border, hollow inside
    r.fill(x, y, w, h)   solid rock       r.cut(x, y, w, h)    hollow again
    r.plat(x, y, w)      one-way ledge    r.put(x, y, 'ccc')   any letters, left to right
    r.col(x, y, 'GGG')   letters, downward
    r.ladder(x, y0, y1)
    (a shutter drawn on one side of a doorway is copied to the other side for you)
    hdoor(a, b, gy)      doorway between side-by-side rooms; gy = standing row (world cells)
    vdoor(a, b, gx)      ladder hole between stacked rooms
x, y are cells inside the room (0, 0 = its top-left corner, part of the border).

Letters
  #  solid     .  open     x  false wall (looks solid, isn't)
  -  one-way ledge    H  ladder     ^  broken glass    ~  water (stings)   =  black water (deadly)
  B  cracked glass: any shot     R  sealing wax: Arc Lance    G  copper: Squibs
  Y  flint: Flint Dash           C  clinker: Cinders          D  Hearth door: Hearth Key
  I  portcullis: shut while the room's boss is awake          X  flood gate: opens in the escape
  V  draft: lifts Wick in Ember Form     W  a draft that only blows in the escape
  1 Ember Form  2 Squibs  3 Cinders  4 Puff Valve  5 Fan Wick  6 Soot Hooks  7 Kindle Coil
  8 Flint Dash  9 Mainspring  0 Oilskin  A Arc Lance  ! Hearth Key  * Ghostlight  @ the Hearth
  k energy flask  q squib satchel
  S  save lamp (2 cells tall, put S on the standing row)      E  the street lamp (way out)
  P  start;  enemies and bosses: letters in tools/content.py
"""
SW, SH = 16, 12
GX, GY = 8, 10
GW, GH = GX * SW, GY * SH
ZONES = 'GKJCFN'
ZONE_NAMES = ['THE GUTTERS', 'CLOCKWORKS', 'GLASSHOUSE', 'COLD CISTERNS', 'THE FOUNDRY', 'NIGHTWELL']
grid = [['#'] * GW for _ in range(GH)]
ROOMS = []

class Room:
    def __init__(s, name, sx, sy, w, h, zone):
        s.name, s.sx, s.sy, s.w, s.h, s.zone = name, sx, sy, w, h, zone
        s.x0, s.y0, s.W, s.H = sx * SW, sy * SH, w * SW, h * SH
        s.cut(1, 1, s.W - 2, s.H - 2)
    def set(s, x, y, c):
        assert 0 <= x < s.W and 0 <= y < s.H, (s.name, x, y, c)
        grid[s.y0 + y][s.x0 + x] = c
    def fill(s, x, y, w=1, h=1, c='#'):
        for j in range(h):
            for i in range(w): s.set(x + i, y + j, c)
        return s
    def cut(s, x, y, w=1, h=1): return s.fill(x, y, w, h, '.')
    def plat(s, *specs):
        for (x, y, w) in specs: s.fill(x, y, w, 1, '-')
        return s
    def put(s, x, y, t):
        for i, c in enumerate(t):
            if c != ' ': s.set(x + i, y, c)
        return s
    def col(s, x, y, t):
        for j, c in enumerate(t): s.set(x, y + j, c)
        return s
    def ladder(s, x, y0, y1): return s.fill(x, y0, 1, y1 - y0 + 1, 'H')
    def block(s, *specs):                          # several solid boxes
        for b in specs: s.fill(*b)
        return s
def room(*a):
    r = Room(*a); ROOMS.append(r); return r
def hdoor(a, b, gy, hgt=3):
    """a is left of b; opens both walls, rows gy-hgt+1 .. gy"""
    x = b.x0
    assert a.x0 + a.W == x, (a.name, b.name)
    for y in range(gy - hgt + 1, gy + 1): grid[y][x - 1] = grid[y][x] = '.'
def vdoor(a, b, gx, down=3):
    """a is above b: a ladder from a's floor down into b"""
    y = b.y0
    assert a.y0 + a.H == y, (a.name, b.name)
    for k in range(-1, down): grid[y + k][gx] = 'H'

# =============================================================================== THE SURFACE AND THE FLUE
surf = room('LAMPLIGHT ROW', 2, 0, 3, 1, 'G')
flue = room('THE GREAT FLUE', 3, 1, 1, 8, 'G')
gE = room('LOFT OVER THE DRAIN', 1, 0, 1, 1, 'G')
surf.block((1, 1, 8, 4), (39, 1, 8, 4), (9, 1, 4, 2), (35, 1, 4, 2), (1, 9, 5, 2), (42, 9, 5, 2))
surf.put(27, 10, 'P').put(18, 10, 'E').put(38, 10, 'c').plat((11, 8, 4), (32, 8, 4))
vdoor(surf, flue, 56, 11)

# The flue: eight screens tall. Ladders zig-zag between its floors; each floor
# also has a ledge you can drop through, and that is where the drafts rise later.
LEVELS = [10, 22, 34, 46, 58, 70, 82]                        # standing rows
flue.block((1, 1, 2, 5), (13, 1, 2, 4))
for i, y in enumerate(LEVELS):
    hole = 5 if i % 2 else 9
    flue.fill(1, y + 1, 14, 1)
    flue.put(hole, y + 1, 'XX' if y == 82 else '--')
    for x in (hole, hole + 1): flue.col(x, y + 2, 'W' * (11 if y < 82 else 11))
for i, y in enumerate(LEVELS[:-1]): flue.ladder(12 if i % 2 == 0 else 3, y + 1, y + 12)
flue.plat((1, 17, 3), (12, 29, 3), (1, 41, 3), (12, 53, 3), (1, 65, 3), (12, 77, 3))
flue.put(5, 34, 'c').put(13, 46, 'S').put(6, 58, 'c').put(9, 66, 'f').put(1, 64, 'q').put(6, 82, 'c').put(8, 29, 'f')

# =============================================================================== GUTTERS
gA = room('DRIPSTONE WALK', 1, 1, 2, 1, 'G')
gB = room('WEEPING SHAFT', 0, 0, 1, 3, 'G')
gC = room('THE OLD SPILLWAY', 1, 2, 2, 1, 'G')
gD = room('SUNKEN ROW', 0, 3, 3, 1, 'G')
hdoor(gA, flue, 22); hdoor(gB, gA, 22); hdoor(gE, surf, 8, 2); hdoor(gB, gC, 34); hdoor(gD, flue, 46)
gA.block((1, 1, 30, 2), (6, 3, 5, 1), (20, 3, 6, 1), (8, 9, 4, 2), (15, 9, 2, 2), (17, 8, 3, 3), (22, 9, 3, 2))
gA.put(13, 10, 'c').put(20, 10, '^^').put(27, 10, 'c').put(14, 4, 'f')
gB.block((1, 1, 3, 5), (12, 1, 3, 4), (1, 23, 12, 1), (14, 23, 1, 1)).ladder(13, 23, 34)
gB.plat((10, 21, 3), (5, 19, 4), (1, 17, 3), (5, 15, 4), (10, 13, 4), (5, 11, 4), (1, 9, 3)).put(2, 8, 'k')
gB.put(3, 34, 'S').put(8, 22, 'c').put(6, 12, 'f').plat((4, 30, 5))
gC.block((1, 1, 30, 3), (7, 4, 4, 2), (21, 4, 10, 3), (4, 9, 3, 2), (10, 9, 2, 2), (12, 8, 3, 3), (15, 9, 2, 2))
gC.put(8, 10, 'c').put(19, 10, 'c').put(24, 10, '1')
gC.block((26, 7, 5, 3), (29, 10, 2, 1)).set(28, 11, '.')     # a crawl, then a drop into Sunken Row
gD.block((1, 1, 46, 2), (23, 3, 5, 2), (34, 3, 6, 7), (22, 9, 2, 2), (24, 8, 3, 3), (27, 9, 2, 2), (14, 9, 4, 2), (1, 3, 2, 5))
gD.col(44, 0, '...').put(42, 10, 'c').put(20, 10, 'c').put(11, 10, 'c').put(12, 4, 'f')
gD.col(30, 3, 'VVVVVVVV').fill(31, 5, 3, 1).put(32, 4, 'q')  # ride the draft up as an ember
gD.put(6, 10, '2').fill(3, 3, 1, 5).col(3, 8, 'xxx').put(1, 10, 'q')
gE.block((1, 9, 15, 2), (1, 1, 14, 2), (10, 3, 1, 4)).col(10, 7, 'GG').put(3, 8, 'k').put(6, 5, 'h')
gE.set(6, 5, '.'); gE.set(6, 3, 'h')

# =============================================================================== CLOCKWORKS
kA = room('WINDING HALL', 4, 2, 2, 1, 'K')
kB = room('THE ESCAPEMENT', 6, 1, 1, 3, 'K')
kC = room('MAINSPRING LOFT', 4, 1, 2, 1, 'K')
kD = room('KEEPERS NOOK', 7, 2, 1, 1, 'K')
kE = room('BELFRY PIT', 4, 3, 2, 1, 'K')
kF = room('CHIME GALLERY', 5, 0, 3, 1, 'K')
kG = room('COG CUPBOARD', 7, 1, 1, 1, 'K')
kH = room('RATCHET CELLAR', 7, 3, 1, 1, 'K')
hdoor(flue, kA, 34); hdoor(kA, kB, 34); hdoor(kB, kD, 34); hdoor(kC, kB, 22); hdoor(kE, kB, 46)
hdoor(flue, kE, 46); hdoor(kB, kG, 22, 1); hdoor(kB, kH, 46)
kA.col(0, 8, 'GGG').block((1, 1, 30, 2), (7, 9, 3, 2), (17, 9, 2, 2), (19, 8, 3, 3), (22, 9, 2, 2), (10, 3, 3, 1), (24, 3, 5, 1))
kA.plat((11, 7, 4)).put(13, 6, 'j').put(20, 7, 'o').put(26, 6, 'd').put(28, 10, 'j')
kB.block((1, 11, 5, 1), (10, 11, 5, 1), (1, 23, 7, 1), (9, 23, 6, 1)).ladder(8, 23, 34).plat((6, 11, 4))
kB.plat((10, 19, 4), (3, 15, 4), (6, 7, 6), (1, 4, 3), (1, 30, 4), (11, 28, 4))
kB.put(12, 18, 'v').put(4, 17, 'd').put(3, 34, 'j').put(12, 22, 'c').col(15, 32, 'CCC')
vdoor(kF, kB, 104, 7)
kC.block((1, 1, 30, 2), (24, 8, 4, 3), (16, 7, 5, 4), (9, 3, 3, 5), (1, 3, 4, 4)).put(21, 10, '^^^').put(18, 6, 'v')
kC.put(13, 10, 'j').put(3, 10, '3').put(25, 7, 'o')
kD.block((1, 1, 14, 3), (11, 8, 4, 3)).put(6, 10, 'S').put(13, 7, 'q')
kE.col(0, 8, 'GGG').col(1, 8, 'III').col(31, 8, 'III').fill(1, 1, 30, 1).put(17, 6, 'M').put(15, 10, '4')
kE.plat((5, 8, 4), (23, 8, 4))
kF.block((1, 1, 46, 1), (1, 8, 4, 3), (8, 9, 3, 2), (16, 8, 5, 3), (34, 2, 3, 5), (34, 9, 3, 2), (42, 7, 5, 4))
kF.put(3, 7, '5').put(13, 10, 'j').put(17, 7, 'o').put(18, 5, 'd').put(30, 10, 'c').put(39, 5, 'd').put(45, 6, 'q')
kG.block((1, 1, 14, 5), (1, 8, 4, 2)).put(12, 10, 'k').put(8, 10, 'c')
kH.fill(1, 1, 14, 4).put(12, 10, 'q').put(7, 10, 'v')

# =============================================================================== GLASSHOUSE
jA = room('THE POTTING STEPS', 1, 4, 2, 1, 'J')
jB = room('VINE STAIR', 0, 4, 1, 3, 'J')
jC = room('SEEDBED', 1, 6, 2, 1, 'J')
jD = room('HOT FRAME', 1, 5, 1, 1, 'J')
jE = room('LAMP OF MOTHS', 2, 5, 1, 1, 'J')
hdoor(jA, flue, 58); hdoor(jB, jA, 58); hdoor(jB, jD, 70, 1); hdoor(jB, jC, 82); hdoor(jE, flue, 70)
jA.col(31, 8, 'CCC').block((1, 1, 30, 1), (22, 9, 4, 2), (13, 8, 5, 3), (5, 9, 4, 2), (9, 2, 4, 2), (24, 2, 5, 1))
jA.put(15, 7, 'g').put(20, 10, 'j').put(10, 6, 'i').put(28, 10, 'j')
jB.block((1, 11, 10, 1), (14, 11, 1, 1), (5, 23, 10, 1)).plat((11, 11, 3), (2, 8, 4), (8, 5, 4), (1, 23, 4))
jB.plat((7, 19, 5), (11, 15, 3), (8, 31, 4), (3, 27, 4)).put(9, 4, 'q').put(13, 22, 'S').put(3, 14, 'i').put(7, 10, 'g').put(5, 34, 'g')
jC.block((1, 1, 30, 1), (6, 9, 3, 2), (12, 8, 3, 3), (17, 9, 2, 2), (21, 2, 4, 5), (28, 2, 3, 5))
jC.put(13, 7, 'g').put(10, 10, 'j').put(17, 5, 'i').put(29, 10, '6').put(22, 10, '^^')
jC.cut(25, 0, 3, 2); jE.plat((9, 11, 3))                     # a sooty chimney up to the moths
jD.block((1, 1, 14, 3), (1, 4, 5, 6)).put(12, 10, '7').put(9, 10, 'g')
jE.fill(1, 1, 14, 1).put(6, 4, 'Q').put(3, 10, '8').col(15, 8, 'YYY').col(14, 8, 'III')

# =============================================================================== COLD CISTERNS
cA = room('SLUICE WALK', 4, 5, 2, 1, 'C')
cB = room('THE STANDPIPE', 6, 4, 1, 3, 'C')
cC = room('ICE LOCKER', 7, 4, 1, 1, 'C')
cD = room('FROST GALLERY', 4, 4, 2, 1, 'C')
cE = room('THE SUMP', 4, 6, 2, 1, 'C')
cF = room('PUMP KEEPERS CELL', 7, 5, 1, 1, 'C')
cG = room('BLACKWATER LOCK', 7, 6, 1, 1, 'C')
hdoor(flue, cA, 70); hdoor(cA, cB, 70); hdoor(cD, cB, 58); hdoor(cB, cC, 58); hdoor(cB, cF, 70); hdoor(cE, cB, 82); hdoor(cB, cG, 82)
cA.col(0, 8, 'YYY').block((1, 1, 30, 1), (5, 9, 2, 2), (10, 9, 6, 2), (20, 9, 3, 2)).put(7, 10, '~~~').put(16, 10, '~~~~')
cA.put(13, 2, 'h').put(21, 2, 'h').put(27, 10, 'v').put(26, 4, 'z')
cB.block((1, 11, 5, 1), (10, 11, 5, 1), (1, 23, 7, 1), (9, 23, 6, 1)).ladder(8, 23, 34).plat((6, 11, 4))
cB.plat((11, 19, 3), (4, 15, 4), (2, 8, 3), (10, 5, 4), (1, 30, 4), (11, 28, 4)).put(12, 4, 'q').put(9, 16, 'i').put(12, 22, 'v').put(4, 34, 'v')
cC.block((1, 1, 14, 3), (6, 8, 2, 3), (10, 4, 1, 4)).col(10, 8, 'GGG').put(13, 10, 'k').put(4, 4, 'h')
cD.block((1, 1, 30, 1), (25, 9, 3, 2), (18, 8, 3, 3), (10, 7, 4, 4), (5, 9, 2, 2)).put(21, 10, '~~~~').put(14, 10, '^^^^')
cD.put(12, 2, 'h').put(23, 5, 'i').put(17, 4, 'z').put(3, 10, '9')
cE.fill(1, 1, 30, 1).col(31, 8, 'III').put(14, 4, 'L').put(4, 10, '0').plat((4, 8, 4), (22, 8, 4), (13, 7, 5))
cF.fill(1, 1, 14, 3).put(6, 10, 'S').put(12, 10, 'q')
cG.block((1, 1, 14, 2), (2, 8, 2, 3), (12, 8, 3, 3)).fill(4, 8, 8, 3, '=').put(13, 7, 'q')

# =============================================================================== FOUNDRY
fA = room('QUENCHING WELL', 7, 7, 1, 2, 'F')
fB = room('HAMMER LINE', 5, 8, 2, 1, 'F')
fC = room('THE CASTING FLOOR', 4, 7, 3, 1, 'F')
fD = room('CRUCIBLE', 4, 9, 3, 1, 'F')
fE = room('STOKERS REST', 7, 9, 1, 1, 'F')
fF = room('THE STRONGBOX', 4, 8, 1, 1, 'F')
hdoor(fB, fA, 106); hdoor(fC, fA, 94); hdoor(flue, fC, 94); hdoor(fD, fE, 118); hdoor(fF, fB, 106)
vdoor(cG, fA, 120, 11); vdoor(fA, fE, 115, 11)
fA.fill(1, 11, 14, 1).ladder(12, 11, 22).put(4, 10, 'c').put(6, 22, 'm').plat((1, 18, 4)).put(2, 17, 'q')
fB.col(0, 8, 'RRR').block((1, 1, 30, 2), (24, 9, 3, 2), (15, 8, 4, 3), (9, 9, 2, 2)).put(21, 10, 'm').put(16, 7, 'v').put(17, 4, 'd').put(5, 10, 'A').put(10, 8, 'o')
fC.col(47, 8, 'RRR').col(0, 8, 'RRR').block((1, 1, 46, 1), (40, 9, 3, 2), (28, 7, 4, 4), (19, 8, 5, 3), (8, 2, 1, 6)).col(8, 8, 'CCC')
fC.put(36, 10, 'm').put(29, 6, 'v').put(22, 7, 'o').put(24, 10, '^^^^').put(21, 4, 'd').put(14, 10, 'm').put(5, 10, 'k').plat((33, 5, 4)).put(35, 4, 'q')
fD.fill(1, 1, 46, 1).col(47, 8, 'III').put(22, 8, 'Z').put(5, 10, '*').plat((10, 8, 5), (33, 8, 5), (21, 7, 6))
fE.col(0, 8, 'RRR').block((5, 1, 10, 4)).put(9, 10, 'S').put(13, 10, 'q')
fF.block((1, 1, 14, 3), (7, 9, 2, 2)).put(4, 10, '!').put(11, 10, 'v')

# =============================================================================== NIGHTWELL
nA = room('SNUFFED NAVE', 1, 7, 2, 1, 'N')
nB = room('THE LONG DARK', 0, 7, 1, 3, 'N')
nC = room('THE HEARTH', 1, 9, 2, 1, 'N')
nD = room('LAST WICK', 1, 8, 2, 1, 'N')
nE = room('ASH STAIR', 3, 9, 1, 1, 'N')
hdoor(nA, flue, 94); hdoor(nB, nA, 94); hdoor(nB, nD, 106); hdoor(nB, nC, 118); hdoor(nC, nE, 118)
nA.col(31, 8, 'DDD').block((1, 1, 30, 1), (23, 8, 4, 3), (14, 8, 6, 3), (7, 9, 3, 2), (8, 2, 5, 2)).put(20, 10, '^^^')
nA.put(16, 7, 'g').put(25, 4, 'z').put(11, 10, 'm').put(18, 2, 'h').put(10, 4, 'h')
nB.block((1, 11, 5, 1), (10, 11, 5, 1), (6, 23, 9, 1)).plat((6, 11, 4), (2, 8, 3), (1, 23, 5), (9, 19, 4), (3, 15, 4), (8, 31, 4), (3, 27, 4))
nB.put(4, 5, 'z').put(9, 22, 'm').put(11, 16, 'z').put(6, 34, 'g')
nD.block((1, 1, 30, 2), (12, 9, 3, 2), (22, 3, 1, 5)).put(5, 10, 'S').put(17, 10, 'm').col(22, 8, 'CCC').put(26, 10, 'k').put(29, 10, 'q')
nC.fill(1, 1, 30, 1).col(0, 8, 'III').put(15, 3, 'N').put(16, 10, '@').plat((5, 8, 4), (23, 8, 4)).col(31, 8, 'XXX')
vdoor(flue, nE, 60, 11)
nE.plat((2, 8, 4))

SHUTTERS = 'BRGYCDX'
def double_shutters():
    """A doorway is two cells deep, one in each room, and the camera only ever shows
    the room Wick is in. So a shutter placed on one side is copied to the other:
    otherwise it would look like an open corridor with an invisible wall in it.
    (break_column() in world.c opens both halves together.)"""
    for y in range(GH):
        for x in range(SW, GW, SW):
            a, b = grid[y][x - 1], grid[y][x]
            if a in SHUTTERS and b == '.': grid[y][x] = a
            elif b in SHUTTERS and a == '.': grid[y][x - 1] = b

def build():
    double_shutters()
    rows = [''.join(r) for r in grid]
    assert all(len(r) == GW for r in rows) and len(rows) == GH
    covered = [[None] * GX for _ in range(GY)]
    for i, r in enumerate(ROOMS):
        for y in range(r.sy, r.sy + r.h):
            for x in range(r.sx, r.sx + r.w):
                assert covered[y][x] is None, (r.name, x, y); covered[y][x] = i
    assert all(c is not None for l in covered for c in l), covered
    return rows, covered
