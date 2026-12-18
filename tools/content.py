"""Game content that is pure data: weapons, abilities, items, enemies, bosses, text.

Edit this file to add or rebalance weapons, enemies and bosses, rename items or
rewrite the story. `make` turns it into src/content.h + src/content.c; the C
engine interprets these tables, so most changes need no C at all.

Rules
  * ENEMIES order defines the E_* ids. Bosses (size 32) must come last.
  * ITEMS order defines the item metatiles. Their icons are in tools/art_tiles.py
    (ITEM_ART, by id); enemy/boss/projectile art is in tools/art_sprites.py.
  * Text is upper case: the font only has ASCII 32..90 (space to Z).
  * Units: speeds of enemies are 1/8 px per frame (8 = 1 px/frame); weapon
    speeds are whole px per frame; times are frames (60 = 1 second).
"""

# =========================================================================== weapons
# Button 1 fires; DOWN + 1 switches to the next weapon you own; UP fires upward,
# UP with LEFT/RIGHT fires diagonally.
#   pattern  straight | spread (3 in a fan) | missile (speeds up) | wave (snakes)
#            | bomb (dropped in Ember Form only; never in the weapon cycle)
#   speed px/frame   life frames   dmg per hit   cooldown frames   max on screen
#   pierce  passes through enemies     walls  passes through walls
#   breaks  block letters it shatters (world.py)     ammo  squibs used per shot
#   sprites (right, left, up, up-right, up-left)
WEAPONS = [
    dict(id='SPARK',  name='SPARK',  pattern='straight', speed=5, life=40, dmg=2, cooldown=7, max=3,
         pierce=False, walls=False, breaks='B',   sprites=('SPARK',) * 5, sfx='SHOOT', ammo=0),
    dict(id='FAN',    name='FAN WICK', pattern='spread', speed=4, life=22, dmg=2, cooldown=15, max=6,
         pierce=False, walls=False, breaks='B',   sprites=('FAN',) * 5, sfx='SHOOT', ammo=0),
    dict(id='LANCE',  name='ARC LANCE', pattern='straight', speed=7, life=30, dmg=4, cooldown=10, max=3,
         pierce=True,  walls=False, breaks='BR',  sprites=('LANCE', 'LANCE', 'LANCE_V', 'LANCE_R', 'LANCE_L'), sfx='ZAP', ammo=0),
    dict(id='SQUIB',  name='SQUIBS', pattern='missile',  speed=6, life=60, dmg=10, cooldown=24, max=2,
         pierce=False, walls=False, breaks='BG',  sprites=('SQUIB_R', 'SQUIB_L', 'SQUIB_U', 'SQUIB_R', 'SQUIB_L'), sfx='BREAK', ammo=1),
    dict(id='GHOST',  name='GHOSTLIGHT', pattern='wave', speed=4, life=48, dmg=5, cooldown=11, max=3,
         pierce=True,  walls=True,  breaks='',    sprites=('GHOST',) * 5, sfx='ZAP', ammo=0),
    dict(id='CINDER', name='CINDERS', pattern='bomb',    speed=0, life=45, dmg=6, cooldown=14, max=2,
         pierce=True,  walls=True,  breaks='BC',  sprites=('CINDER',) * 5, sfx='HIT', ammo=0),
]
START_WEAPON = 'SPARK'

# =========================================================================== abilities
ABILITIES = ['ember', 'puff', 'hooks', 'dash', 'coil', 'spring', 'oilskin', 'key']

# =========================================================================== items
# effect  ('weapon', id) | ('ability', name) | ('tank', +max energy) | ('ammo', +max squibs) | ('win',)
# drop    boss id: the item stays hidden until that boss is beaten
ITEMS = [
    dict(char='1', id='EMBER',   name='EMBER FORM',   effect=('ability', 'ember'),
         text=('DOWN: SHRINK TO A LIVE COAL.', 'UP: STAND. DRAFTS LIFT YOU.')),
    dict(char='2', id='SQUIB',   name='SQUIBS',       effect=('weapon', 'SQUIB'),
         text=('FEW BUT FIERCE. DOWN+1 SWAPS.', 'BLASTS GREEN COPPER PLATES.')),
    dict(char='3', id='CINDER',  name='CINDERS',      effect=('weapon', 'CINDER'),
         text=('PRESS 1 AS AN EMBER TO DROP.', 'CRUMBLES GREY CLINKER.')),
    dict(char='4', id='PUFF',    name='PUFF VALVE',   effect=('ability', 'puff'), drop='BELLJAW',
         text=('PRESS 2 IN MIDAIR', 'FOR A SECOND JUMP.')),
    dict(char='5', id='FAN',     name='FAN WICK',     effect=('weapon', 'FAN'),
         text=('THREE SPARKS AT ONCE.', 'DOWN+1 SWITCHES WEAPONS.')),
    dict(char='6', id='HOOKS',   name='SOOT HOOKS',   effect=('ability', 'hooks'),
         text=('HOLD TOWARD A WALL TO CLING,', 'THEN PRESS 2 TO KICK OFF.')),
    dict(char='7', id='COIL',    name='KINDLE COIL',  effect=('ability', 'coil'),
         text=('HOLD 1 UNTIL YOU GLOW,', 'LET GO FOR A BLAZING SHOT.')),
    dict(char='8', id='DASH',    name='FLINT DASH',   effect=('ability', 'dash'), drop='MOTHWIDOW',
         text=('TAP A DIRECTION TWICE.', 'SMASHES YELLOW FLINT.')),
    dict(char='9', id='SPRING',  name='MAINSPRING',   effect=('ability', 'spring'),
         text=('FRESHLY WOUND:', 'EVERY JUMP GOES HIGHER.')),
    dict(char='0', id='OILSKIN', name='OILSKIN',      effect=('ability', 'oilskin'), drop='DIVER',
         text=('WATER CANNOT QUENCH YOU,', 'NOT EVEN BLACK WATER.')),
    dict(char='A', id='LANCE',   name='ARC LANCE',    effect=('weapon', 'LANCE'),
         text=('PIERCES EVERYTHING ALIVE.', 'MELTS RED SEALING WAX.')),
    dict(char='!', id='KEY',     name='HEARTH KEY',   effect=('ability', 'key'),
         text=('THE LAST DOOR IS AT', 'THE FOOT OF THE FLUE.')),
    dict(char='*', id='GHOST',   name='GHOSTLIGHT',   effect=('weapon', 'GHOST'), drop='SMELTER',
         text=('DRIFTS THROUGH WALLS.', 'THE DARK CANNOT SNUFF IT.')),
    dict(char='k', id='TANK',    name='ENERGY FLASK', effect=('tank', 10),
         text=('MAXIMUM ENERGY +10.', 'ENERGY FULLY RESTORED.')),
    dict(char='q', id='PACK',    name='SQUIB SATCHEL', effect=('ammo', 5),
         text=('CARRY 5 MORE SQUIBS.', '')),
    # relighting the Hearth starts the escape
    dict(char='@', id='HEARTH',  name='THE HEARTH BURNS!', effect=('win',), drop='SNUFFER',
         text=('THE DEEP ICE IS THAWING.', 'RIDE THE DRAFTS UP THE FLUE!')),
]

# =========================================================================== enemies
# Each enemy combines a MOVE and an ATTACK, tuned by numbers. No C needed.
#
# MOVES      param meaning
#   still    -                        never moves (drops to the floor)
#   walk     hop period (0 = no hops) walks, turns at walls and ledges; may hop
#   fly      sight range (px)         drifts toward the player when close; stops at walls
#   patrol   distance (px)            flies back and forth around home, bobbing
#   hop      wait (frames)            waits, then leaps toward the player
#   sine     height (px)              floats up and down, drifting at the player
#   charge   sight range (px)         rests until the player is level, then rushes
#   orbit    width (px)               loops a figure of eight around home (bosses)
#   dive     sight range (px)         hangs from above, drops on the player, winds back up
#   cling    -                        crawls all the way around floors, walls and ceilings
# speed: 1/8 px per frame (walk 4 = half a pixel a frame).
#
# ATTACKS    (every `period` frames, if the player is within `range` px; 0 = any)
#   none | aimed | forward | forward3 | spread3 | down | ring (8 ways) | both | summon
# shot: shot speed 1-3 px/frame.   shot_dmg: energy a shot takes.
#
# Bosses (size 32, listed last): art, phases (used while boss energy <= its hp),
# weak_to (weapon ids that can hurt it; default all).
def enemy(id, char, hp, dmg, hitbox, frames, anim=3, move='still', speed=0, param=0,
          attack='none', period=0, range=0, shot=2, shot_dmg=5, summon=None):
    return dict(id=id, char=char, hp=hp, dmg=dmg, hitbox=hitbox, frames=frames, anim=anim, size=16,
                phases=[dict(hp=hp, move=move, speed=speed, param=param, attack=attack, period=period,
                             range=range, shot=shot, shot_dmg=shot_dmg, summon=summon)])

def boss(id, char, hp, dmg, hitbox, art, phases, weak_to=None):
    full = []
    for p in phases:
        q = dict(move='still', speed=0, param=0, attack='none', period=0, range=0, shot=2, shot_dmg=8, summon=None)
        q.update(p); full.append(q)
    return dict(id=id, char=char, hp=hp, dmg=dmg, hitbox=hitbox, art=art, anim=4, size=32,
                phases=full, weak_to=weak_to)

ENEMIES = [
    enemy('TICK',   'c', hp=4, dmg=5, hitbox=(1, 4, 14, 12), frames=('TICK1', 'TICK2'), move='walk', speed=5),
    enemy('MOTH',   'f', hp=2, dmg=4, hitbox=(2, 2, 12, 10), frames=('MOTH1', 'MOTH2'), move='fly', speed=6, param=96),
    enemy('VALVE',  'v', hp=8, dmg=5, hitbox=(2, 2, 12, 14), frames=('VALVE1', 'VALVE2'), anim=5,
          attack='aimed', period=120, range=140),
    enemy('SPRING', 'j', hp=6, dmg=6, hitbox=(2, 3, 12, 13), frames=('SPRING2', 'SPRING1'), anim='state',
          move='hop', speed=9, param=50),
    enemy('KEYFLY', 'd', hp=4, dmg=5, hitbox=(2, 3, 12, 11), frames=('KEYFLY1', 'KEYFLY2'), anim=2,
          move='patrol', speed=8, param=56, attack='down', period=70, range=80),
    enemy('THORN',  'g', hp=8, dmg=6, hitbox=(2, 3, 12, 13), frames=('THORN1', 'THORN2'), anim=4,
          attack='spread3', period=110, range=130),
    enemy('PUFFER', 'i', hp=6, dmg=6, hitbox=(2, 2, 12, 11), frames=('PUFFER1', 'PUFFER2'), anim=4,
          move='sine', speed=3, param=20, attack='ring', period=160, range=110, shot=1),
    enemy('RAM',    'm', hp=14, dmg=10, hitbox=(2, 2, 12, 14), frames=('RAM2', 'RAM1'), anim='state',
          move='charge', speed=24, param=112, shot_dmg=8),
    enemy('GLOOM',  'z', hp=8, dmg=8, hitbox=(3, 3, 10, 11), frames=('GLOOM1', 'GLOOM2'), anim=3,
          move='fly', speed=6, param=130, attack='aimed', period=120, range=120, shot=2, shot_dmg=7),
    enemy('HOOK',   'h', hp=6, dmg=8, hitbox=(3, 1, 10, 14), frames=('HOOK2', 'HOOK1'), anim='state',
          move='dive', speed=24, param=28),
    enemy('COG',    'o', hp=8, dmg=7, hitbox=(2, 2, 12, 12), frames=('COG1', 'COG2'), anim=2, move='cling', speed=7),
    # ---- bosses (keep last)
    boss('BELLJAW',   'M', hp=50, dmg=10, hitbox=(3, 4, 26, 28), art='BELLJAW', phases=[
        dict(hp=50, move='hop', speed=10, param=50, attack='both', period=90),
        dict(hp=24, move='hop', speed=13, param=28, attack='ring', period=80, shot=1)]),
    boss('MOTHWIDOW', 'Q', hp=70, dmg=10, hitbox=(5, 4, 22, 22), art='MOTHWIDOW', phases=[
        dict(hp=70, move='orbit', speed=5, param=64, attack='summon', period=130, summon='MOTH'),
        dict(hp=45, move='orbit', speed=7, param=64, attack='spread3', period=70),
        dict(hp=20, move='fly', speed=7, param=255, attack='ring', period=80, shot=1)]),
    boss('DIVER',     'L', hp=90, dmg=12, hitbox=(4, 2, 24, 26), art='DIVER', phases=[
        dict(hp=90, move='orbit', speed=5, param=90, attack='aimed', period=50),
        dict(hp=55, move='fly', speed=6, param=255, attack='down', period=30, shot=2),
        dict(hp=28, move='orbit', speed=9, param=96, attack='ring', period=60)]),
    boss('SMELTER',   'Z', hp=120, dmg=15, hitbox=(3, 5, 26, 27), art='SMELTER', phases=[
        dict(hp=120, move='walk', speed=9, param=110, attack='forward3', period=80, shot=2, shot_dmg=10),
        dict(hp=70, move='charge', speed=26, param=255, attack='both', period=70, shot=2, shot_dmg=10),
        dict(hp=35, move='hop', speed=14, param=24, attack='ring', period=70, shot=2, shot_dmg=10)]),
    boss('SNUFFER',   'N', hp=150, dmg=15, hitbox=(5, 4, 22, 24), art='SNUFFER', weak_to=['GHOST', 'SQUIB'], phases=[
        dict(hp=150, move='orbit', speed=5, param=80, attack='aimed', period=40, shot=2, shot_dmg=10),
        dict(hp=95, move='orbit', speed=7, param=100, attack='summon', period=110, summon='GLOOM'),
        dict(hp=50, move='fly', speed=9, param=255, attack='ring', period=64, shot=2, shot_dmg=10)]),
]

# =========================================================================== text (column, row, text)
STORY_TEXT = [
    (3, 3, 'UNDER THE CITY OF CINDERMOOR'),
    (3, 4, 'THE GREAT HEARTH HAS DIED.'),
    (3, 6, 'FROST CREEPS UP THE CHIMNEYS.'),
    (3, 7, 'SOMETHING BELOW IS PUTTING'),
    (3, 8, 'OUT THE LIGHTS, ONE BY ONE.'),
    (3, 11, 'YOU ARE WICK, LAST OF THE'),
    (3, 12, 'CLOCKWORK LAMPLIGHTERS.'),
    (3, 14, 'CLIMB DOWN THE GREAT FLUE.'),
    (3, 15, 'LIGHT THE HEARTH. COME HOME.'),
]
ENDING_TEXT = [
    (5, 6, 'CINDERMOOR GLOWS AGAIN'),
    (3, 8, 'WARM AIR SIGHS UP THE FLUE,'),
    (3, 9, 'AND ALONG LAMPLIGHT ROW THE'),
    (3, 10, 'LAMPS COME ON, ONE BY ONE.'),
]
ENDING_PERFECT = 'NOT ONE SPARK MISSED!'


# =========================================================================== emit
MOVES = ['still', 'walk', 'fly', 'patrol', 'hop', 'sine', 'charge', 'orbit', 'dive', 'cling']
ATTACKS = ['none', 'aimed', 'forward', 'forward3', 'spread3', 'down', 'ring', 'both', 'summon']
PATTERNS = ['straight', 'spread', 'missile', 'wave', 'bomb']
SFX = ['NONE', 'JUMP', 'SHOOT', 'HIT', 'HURT', 'PICKUP', 'BREAK', 'BOOM', 'SAVE', 'ZAP', 'DOOR']
BLOCKS = 'BRGYC'          # breakable block letters -> bit 0..4
EFFECTS = ['weapon', 'ability', 'tank', 'ammo', 'win']


FRAMES = sorted({f for e in ENEMIES if e['size'] == 16 for f in e['frames']})
FRAME_NO = {f: i for i, f in enumerate(FRAMES)}


def _cstr(s):
    assert all(32 <= ord(c) <= 90 for c in s), f'font has no glyph in {s!r} (use A-Z 0-9 and punctuation)'
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def check():
    """Catch content mistakes with a clear message before C sees them."""
    ids = [e['id'] for e in ENEMIES]
    assert len(set(ids)) == len(ids), 'duplicate enemy id'
    bosses = [i for i, e in enumerate(ENEMIES) if e['size'] == 32]
    assert bosses and bosses == list(range(bosses[0], len(ENEMIES))), 'bosses (size 32) must be listed last'
    assert len(bosses) <= 8, 'at most 8 bosses'
    wids = [w['id'] for w in WEAPONS]
    assert len(WEAPONS) <= 8, 'at most 8 weapons'
    assert len(ABILITIES) <= 8, 'at most 8 abilities (they are bits in one byte)'
    chars = [e['char'] for e in ENEMIES] + [it['char'] for it in ITEMS]
    assert len(set(chars)) == len(chars), 'two things share a map letter'
    for e in ENEMIES:
        assert 1 <= len(e['phases']) <= 3, f'{e["id"]}: 1-3 phases'
        assert e['phases'][0]['hp'] == e['hp'], f'{e["id"]}: first phase hp must equal hp'
        for p in e['phases']:
            assert p['move'] in MOVES, f'{e["id"]}: unknown move {p["move"]!r} (one of {MOVES})'
            assert p['attack'] in ATTACKS, f'{e["id"]}: unknown attack {p["attack"]!r} (one of {ATTACKS})'
            assert p['attack'] != 'summon' or p['summon'] in ids, f'{e["id"]}: summon needs an enemy id'
            assert 0 <= p['speed'] <= 255 and 0 <= p['period'] <= 255 and 0 <= p['param'] <= 255
        for w in (e.get('weak_to') or []): assert w in wids, f'{e["id"]}: weak_to {w}?'
    for w in WEAPONS:
        assert w['pattern'] in PATTERNS, f'{w["id"]}: pattern one of {PATTERNS}'
        assert w['sfx'] in SFX
        assert all(b in BLOCKS for b in w['breaks'])
    for it in ITEMS:
        eff = it['effect']
        assert eff[0] in EFFECTS, f'{it["id"]}: effect one of {EFFECTS}'
        if eff[0] == 'weapon': assert eff[1] in wids, f'{it["id"]}: no weapon {eff[1]}'
        if eff[0] == 'ability': assert eff[1] in ABILITIES, f'{it["id"]}: no ability {eff[1]}'
        if it.get('drop'): assert it['drop'] in [ENEMIES[b]['id'] for b in bosses], f'{it["id"]}: drop from a boss id'
        for line in it['text']: assert len(line) <= 30, line
    assert ITEMS[-1]['effect'] == ('win',), 'the last item must be the win item (the Core)'


def emit(sprite_ids, boss_offsets, total_items, item_mt):
    """sprite_ids: name -> sprite tile; boss_offsets: art -> tile offset; item_mt: item id -> metatile."""
    check()
    ids = [e['id'] for e in ENEMIES]
    eid = {e: i + 1 for i, e in enumerate(ids)}
    bosses = [e for e in ENEMIES if e['size'] == 32]
    wid = {w['id']: i for i, w in enumerate(WEAPONS)}
    phases = []
    h = ['/* generated by tools/content.py - edit that file, not this one */',
         '#ifndef CONTENT_H', '#define CONTENT_H', '',
         '/* ---- enemies */',
         'enum { E_NONE, ' + ', '.join('E_' + i for i in ids) + ', E_COUNT };',
         f'#define E_FIRST_BOSS E_{bosses[0]["id"]}',
         '#define IS_BOSS(t) ((t) >= E_FIRST_BOSS)',
         f'#define NUM_BOSSES {len(bosses)}', f'#define NUM_FRAMES {len(FRAMES)}',
         '#define ANIM_STATE 0xFF',
         'enum { ' + ', '.join('MV_' + m.upper() for m in MOVES) + ' };',
         'enum { ' + ', '.join('AT_' + a.upper() for a in ATTACKS) + ' };',
         'typedef struct {',
         '    unsigned char hp;               /* phase is used while energy <= hp */',
         '    unsigned char move, speed, param;',
         '    unsigned char attack, period, range8, shot, shot_dmg, summon;   /* range in 8 px */',
         '} Phase;',
         'typedef struct {',
         '    unsigned char hp, dmg;          /* hit points (boss: boss energy), touch damage */',
         '    unsigned char hx, hy, hw, hh;   /* touch hitbox inside the sprite */',
         '    unsigned char size;             /* 16 or 32 pixels */',
         '    unsigned char frame_a, frame_b; /* 16 px: index in frame_tile[]; bosses: sprite tile */',
         '    unsigned char anim;             /* frame A when (t >> anim) & 1; ANIM_STATE: when st != 0 */',
         '    unsigned char boss_tiles;       /* bosses: offset of their art in boss_tiles[] */',
         '    unsigned char boss_bit;         /* bosses: bit in boss_dead (0 = not a boss) */',
         '    unsigned char weak_mask;        /* weapons that can hurt it (bit per weapon) */',
         '    unsigned char phase0, nphases;  /* its behaviours in phases[] */',
         '} EnemyDef;',
         'extern const EnemyDef enemy_defs[E_COUNT];',
         'extern const Phase phases[];', '',
         '/* ---- weapons */',
         f'#define NUM_WEAPONS {len(WEAPONS)}', f'#define START_WEAPONS {1 << wid[START_WEAPON]}',
         ''.join(f'#define W_{w["id"]} {i}\n' for i, w in enumerate(WEAPONS)).rstrip(),
         'enum { ' + ', '.join('PAT_' + p.upper() for p in PATTERNS) + ' };',
         ''.join(f'#define BRK_{b} {1 << i}\n' for i, b in enumerate(BLOCKS)).rstrip(),
         'typedef struct {',
         '    unsigned char pattern, speed, life, dmg, cooldown, max;',
         '    unsigned char pierce, walls, breaks;     /* breaks: BRK_* bits */',
         '    unsigned char spr_r, spr_l, spr_u, spr_ur, spr_ul, sfx, ammo;',
         '} WeaponDef;',
         'extern const WeaponDef weapon_defs[NUM_WEAPONS];', '',
         '/* ---- abilities (bits in `abilities`) */',
         ''.join(f'#define AB_{a.upper()} {1 << i}\n' for i, a in enumerate(ABILITIES)).rstrip(), '',
         '/* ---- items: metatile MT_FIRST_ITEM + index */',
         f'#define NUM_ITEM_KINDS {len(ITEMS)}',
         f'#define TOTAL_ITEMS {total_items}',
         'enum { ' + ', '.join('FX_' + e.upper() for e in EFFECTS) + ' };',
         'extern const unsigned char item_effect[NUM_ITEM_KINDS], item_arg[NUM_ITEM_KINDS];',
         'extern const unsigned char item_drop[NUM_ITEM_KINDS];   /* boss bit that reveals it, or 0 */',
         'extern const char *const item_name[NUM_ITEM_KINDS];',
         'extern const char *const item_line1[NUM_ITEM_KINDS];',
         'extern const char *const item_line2[NUM_ITEM_KINDS];', '',
         'typedef struct { unsigned char x, y; const char *s; } TextLine;',
         f'#define STORY_LINES {len(STORY_TEXT)}',
         f'#define ENDING_LINES {len(ENDING_TEXT)}',
         'extern const TextLine story_text[STORY_LINES];',
         'extern const TextLine ending_text[ENDING_LINES];',
         'extern const char ending_perfect[];', '',
         '#endif', '']
    c = ['/* generated by tools/content.py - edit that file, not this one */',
         '#include "content.h"', '',
         'const EnemyDef enemy_defs[E_COUNT] = {',
         '    { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 },   /* E_NONE */']
    boss_bit = {b['id']: 1 << i for i, b in enumerate(bosses)}
    for e in ENEMIES:
        if e['size'] == 32:
            base = sprite_ids['BOSS']
            fa, fb, bt = base + 16, base, boss_offsets[e['art']]
        else:
            fa, fb, bt = FRAME_NO[e['frames'][0]], FRAME_NO[e['frames'][1]], 0
        anim = 'ANIM_STATE' if e['anim'] == 'state' else str(e['anim'])
        weak = 0xFF if not e.get('weak_to') else sum(1 << wid[w] for w in e['weak_to'])
        hx, hy, hw, hh = e['hitbox']
        c.append(f'    {{ {e["hp"]}, {e["dmg"]}, {hx}, {hy}, {hw}, {hh}, {e["size"]}, {fa}, {fb}, {anim}, {bt}, '
                 f'{boss_bit.get(e["id"], 0)}, {weak}, {len(phases)}, {len(e["phases"])} }},   /* E_{e["id"]} */')
        for p in e['phases']:
            phases.append((e['id'], p))
    c += ['};', '', 'const Phase phases[] = {']
    for owner, p in phases:
        c.append(f'    {{ {p["hp"]}, MV_{p["move"].upper()}, {p["speed"]}, {p["param"]}, AT_{p["attack"].upper()}, '
                 f'{p["period"]}, {min(255, p["range"] // 8)}, {p["shot"]}, {p["shot_dmg"]}, '
                 f'{eid[p["summon"]] if p["summon"] else 0} }},   /* {owner} */')
    c += ['};', '', 'const WeaponDef weapon_defs[NUM_WEAPONS] = {']
    for w in WEAPONS:
        brk = ' | '.join(f'BRK_{b}' for b in w['breaks']) or '0'
        spr = ', '.join(str(sprite_ids[s]) for s in w['sprites'])
        c.append(f'    {{ PAT_{w["pattern"].upper()}, {w["speed"]}, {w["life"]}, {w["dmg"]}, {w["cooldown"]}, '
                 f'{w["max"]}, {int(w["pierce"])}, {int(w["walls"])}, {brk}, {spr}, '
                 f'{SFX.index(w["sfx"])}, {w["ammo"]} }},   /* {w["id"]} */')
    c += ['};', '']
    eff, arg, drop = [], [], []
    for it in ITEMS:
        e = it['effect']
        eff.append('FX_' + e[0].upper())
        arg.append(str(wid[e[1]] if e[0] == 'weapon' else (1 << ABILITIES.index(e[1])) if e[0] == 'ability'
                       else e[1] if e[0] in ('tank', 'ammo') else 0))
        drop.append(str(boss_bit[it['drop']] if it.get('drop') else 0))
    c.append('const unsigned char item_effect[NUM_ITEM_KINDS] = { ' + ', '.join(eff) + ' };')
    c.append('const unsigned char item_arg[NUM_ITEM_KINDS] = { ' + ', '.join(arg) + ' };')
    c.append('const unsigned char item_drop[NUM_ITEM_KINDS] = { ' + ', '.join(drop) + ' };')
    t = ['/* generated by tools/content.py: text used by the banked pages (screens.c) */', '#include "content.h"', '']
    cc, c = c, t
    for arr, key in (('item_name', None), ('item_line1', 0), ('item_line2', 1)):
        vals = [it['name'] if key is None else it['text'][key] for it in ITEMS]
        c.append(f'const char *const {arr}[NUM_ITEM_KINDS] = {{ ' + ', '.join(_cstr(v) for v in vals) + ' };')
    c.append('')
    for arr, lines in (('story_text', STORY_TEXT), ('ending_text', ENDING_TEXT)):
        c.append(f'const TextLine {arr}[{len(lines)}] = {{')
        c += [f'    {{ {x}, {y}, {_cstr(s)} }},' for x, y, s in lines]
        c.append('};')
    c.append(f'const char ending_perfect[] = {_cstr(ENDING_PERFECT)};')
    c.append('')
    return '\n'.join(h), '\n'.join(cc), '\n'.join(c)
