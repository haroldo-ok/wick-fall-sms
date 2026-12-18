"""The metatile catalogue: every 16x16 block, its four 8x8 tiles, its property.

The first NZ metatiles are ROLES that every zone draws its own way (metatile 5
is "stone exposed above and left" everywhere); world.c loads the current zone's
version into RAM at zone doors. The rest are common: hazards, blocks, items.
"""
from tiles import *
from art_tiles import *
import art_sprites, content
import world as W

WORLD_ROWS, SCREEN_ROOM = W.build()
ZONES = W.ZONES
NZONES = len(ZONES)

# which enemy frames each zone needs (placed enemies + anything its bosses summon)
by_char = {e['char']: e for e in content.ENEMIES}
by_id = {e['id']: e for e in content.ENEMIES}
zone_frames = [set() for _ in ZONES]
def need(e, z):
    if e['size'] == 16: zone_frames[z].update(e['frames'])
    for p in e['phases']:
        if p['summon']: need(by_id[p['summon']], z)
def zone_at(x, y): return ZONES.index(W.ROOMS[SCREEN_ROOM[y // W.SH][x // W.SW]].zone)
for y, row in enumerate(WORLD_ROWS):
    for x, c in enumerate(row):
        if c in by_char: need(by_char[c], zone_at(x, y))
WINDOW_TILES, zone_spr, zone_frame_map = art_sprites.layout_enemy_window(zone_frames)
S_ = art_sprites.S_
SPR_COMMON = art_sprites.SPR_COMMON
S_['BOSS'] = SPR_COMMON + WINDOW_TILES
SPR_TOTAL = S_['BOSS'] + art_sprites.BOSS_TILES
assert SPR_TOTAL <= 192, f'{SPR_TOTAL} sprite tiles > 192'

PROPS = ['EMPTY', 'SOLID', 'ONEWAY', 'LADDER', 'SPIKE', 'WATER', 'DEEP', 'SAVE', 'EXIT', 'VENT',
         'BREAKB', 'BREAKR', 'BREAKG', 'BREAKY', 'BREAKC', 'DOOR', 'ITEM']
P = {n: i for i, n in enumerate(PROPS)}
BG_PRIORITY = 0x1000

# ===================================================================== zone roles
def over(base, fn):
    im = [list(r) for r in base]; fn(im); return im
def zone_images(z):
    t = ZONE[z]; out = []
    q = [(0, 0), (16, 0), (0, 16), (16, 16)]           # phase = (x & 1) + (y & 1) * 2
    tex = [sub(t['tex'], x, y, 16, 16) for x, y in q]
    bg = [sub(t['bg'], x, y, 16, 16) for x, y in q]
    out += [(f'in{i}', im, 'SOLID') for i, im in enumerate(tex)]
    for m in range(1, 16):
        im = [list(r) for r in tex[0]]; t['trim'](im, m); out.append((f'm{m}', im, 'SOLID'))
    out.append(('fake', tex[0], 'EMPTY'))
    out += [(f'bg{i}', im, 'EMPTY') for i, im in enumerate(bg)]
    for k, fn in enumerate(t['sets']):
        big = over(t['bg'], fn)
        out += [(f'set{k}{i}', sub(big, x, y, 16, 16), 'EMPTY') for i, (x, y) in enumerate(q)]
    out += [('fl0', over(bg[0], t['floor'][0]), 'EMPTY'), ('fl1', over(bg[1], t['floor'][1]), 'EMPTY'),
            ('ce0', over(bg[2], t['ceil'][0]), 'EMPTY'), ('ce1', over(bg[3], t['ceil'][1]), 'EMPTY'),
            ('misc', over(bg[3], t['misc']), 'EMPTY')]
    pl = blank(); t['plat'](pl); out.append(('plat', pl, 'ONEWAY'))
    return out
zone_mts = [zone_images(z) for z in ZONES]
NZ = len(zone_mts[0])
MTID = {name: i for i, (name, _, _) in enumerate(zone_mts[0])}
MT_PROP = [P[p] for _, _, p in zone_mts[0]]

# ===================================================================== common metatiles
COMMON_MT = []
def add_mt(name, im, prop):
    MTID[name] = NZ + len(COMMON_MT); COMMON_MT.append(im); MT_PROP.append(P[prop])
add_mt('ladder', ladder(), 'LADDER')
add_mt('spike', spikes(), 'SPIKE')
add_mt('water1', water(True), 'WATER');       add_mt('water0', water(False), 'WATER')
add_mt('deep1', black_water(True), 'DEEP');   add_mt('deep0', black_water(False), 'DEEP')
add_mt('save1', save_top(), 'EMPTY');         add_mt('save', save_base(), 'SAVE')
add_mt('exit1', save_top(), 'EMPTY');         add_mt('exit', save_base(), 'EXIT')
add_mt('V', vent(), 'VENT')
MT_SPECIAL = NZ + len(COMMON_MT)              # from here on a cell may be hidden at run time
for c, im, p in (('B', blk_glass(), 'BREAKB'), ('R', blk_wax(), 'BREAKR'), ('G', blk_copper(), 'BREAKG'),
                 ('Y', blk_flint(), 'BREAKY'), ('C', blk_clinker(), 'BREAKC'), ('D', door(), 'DOOR'),
                 ('I', gate(), 'DOOR'), ('X', flood_gate(), 'DOOR'), ('W', vent(), 'VENT')):
    add_mt(c, im, p)
MT_FIRST_ITEM = NZ + len(COMMON_MT)
for it in content.ITEMS: add_mt(it['char'], ITEM_ART[it['id']], 'ITEM')
NUM_MT = NZ + len(COMMON_MT)
assert NUM_MT <= 128, 'the RAM metatile table holds 128'

# ===================================================================== tile slots
def quads(im): return [sub(im, x, y, 8, 8) for (x, y) in ((0, 0), (8, 0), (0, 8), (8, 8))]
common = TilePool('common', range(FONT_TILES, 256))
common_entries = [[common.tile(q) for q in quads(im)] for im in COMMON_MT]
def map_tile(mask):                           # bits: 1 up open, 2 right, 4 down, 8 left
    im = blank(8, 8, 6)
    for i in range(8):
        if not mask & 1: im[0][i] = 1
        if not mask & 4: im[7][i] = 1
        if not mask & 8: im[i][0] = 1
        if not mask & 2: im[i][7] = 1
    return im
MAP_TILES = [common.tile(map_tile(m)) for m in range(16)]
MAP_SAVE_TILE = common.tile(parse("""
66666666
66644666
66455466
64511546
64511546
66455466
66644666
66666666
"""))
TAIL = list(range(256 + SPR_TOTAL, 448))
zone_pools, zone_entries = [], []
for z in range(NZONES):
    pool = TilePool(f'zone {ZONES[z]}', list(range(1, FONT_TILES)) + list(common.slots) + TAIL, parent=common)
    ents = [[pool.tile(q) for q in quads(im)] for _, im, _ in zone_mts[z]]
    ents[MTID['fake']] = [e | BG_PRIORITY for e in ents[MTID['fake']]]      # hides Wick behind it
    zone_pools.append(pool); zone_entries.append(ents)
