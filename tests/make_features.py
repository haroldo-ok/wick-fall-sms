"""Writes tests/features.txt: every feature exercised on the real ROM.
Positions come from the world itself, so moving things in world.py is fine."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import content as C, mapgen as M
import world as W
EN, EX, EY, EBX, EBY, EA = 25, 10, 12, 14, 16, 6          # sizeof(Enemy), offsets
BU, B_VX, B_VY, B_DMG, B_BIG = 13, 9, 10, 11, 12          # sizeof(Bullet), offsets
wid = {w['id']: i for i, w in enumerate(C.WEAPONS)}; abit = {a: 1 << i for i, a in enumerate(C.ABILITIES)}
bosses = [e for e in C.ENEMIES if e['size'] == 32]; bbit = {b['id']: 1 << i for i, b in enumerate(bosses)}
out = []
def L(*a): out.extend(a)
def find(c): return [(x, y) for y in range(M.GH) for x in range(M.GW) if M.rows[y][x] == c]
def go(x, y):                                             # arrive the way a respawn does
    L(f'poke save_x {x * 16}', f'poke save_y {y * 16}', 'poke state_timer 1 w1', 'poke game_state 2 w1',
      'waituntil game_state == 1 60 w1', 'poke upd_ct 0 w1', 'waituntil upd_ct > 12 120 w1', 'waituntil grounded == 1 120 w1', 'run 2')
def gear(ab=0, we=1, ammo=0):
    L(f'poke abilities {ab} w1', f'poke weapons_owned {we} w1', f'poke ammo_max {ammo} w1', f'poke ammo {ammo} w1', 'poke cur_weapon 0 w1')
ALL_AB, ALL_WE = 127, (1 << len(C.WEAPONS)) - 1           # everything but the key
def calm(): L(*[f'poke en+{i * EN} 0 w1' for i in range(8)])

L('symbols wickfall.noi', 'echo == title, story, start', 'run 300', 'expectvdp display 1', 'expectcolors 12', 'expect game_state == 0 w1', 'screenshot shots/01_title.ppm',
  'tap 1', 'run 440', 'screenshot shots/02_story.ppm', 'tap 1', 'waituntil game_state == 1 400 w1', 'run 60', 'expect hp == 30 w1', 'expectcolors 8', 'screenshot shots/03_start.ppm',
  'echo == the sprite table in VRAM: HUD, then Wick in four adjoining pieces',
  *[f'expect 0x{0x3F00 + i:X} == 6 v1' for i in range(4)],          # flame, 3, 0, weapon: all on line 7 (the VDP stores y - 1)
  f'expect 0x3F83 == {M.S_["DIGIT0"] + 6} v1', f'expect 0x3F85 == {M.S_["DIGIT0"]} v1',    # "3" "0"
  *[f'expect 0x{0x3F89 + 2 * i:X} == {2 * i} v1' for i in range(4)],  # Wick: tiles 0, 2, 4, 6
  'expect 0x3F04 == 142 v1', 'expect 0x3F05 == 142 v1', 'expect 0x3F06 == 158 v1', 'expect 0x3F07 == 158 v1',
  'echo == walk, jump, short hop', 'hold right', 'run 30', f'expect px > {M.start[0] * 16 + 30} s16', 'hold none', 'run 5',
  'hold 2', 'run 18', f'expect py < {M.start[1] * 16 - 30} s16', 'hold none', 'waituntil grounded == 1 60 w1',
  'tap 2', 'run 12', f'expect py > {M.start[1] * 16 - 34} s16', 'run 30')

L('echo == weapons'); gear(0, ALL_WE, 9)
sx, sy = M.start; go(sx, sy); calm()
for w in C.WEAPONS:
    if w['pattern'] == 'bomb': continue
    i = wid[w['id']]
    L(f'echo -- {w["id"]}', f'poke cur_weapon {i} w1', 'poke facing 0 w1', 'run 75', 'tap 1', 'run 1', 'expect pb > 0 w1', f'expect pb+1 == {i} w1', f'expect pb+{B_VX} > 0 s8')
    if w['pattern'] == 'spread': L(f'expect pb+{BU * 2} > 0 w1')
    if w['ammo']: L('expect ammo == 8 w1')
    L(f'screenshot shots/04_{w["id"].lower()}.ppm')
L('echo -- aim up, then diagonal', 'poke cur_weapon 0 w1', 'run 75', 'hold up', 'run 2', 'hold up+1', 'run 2', f'expect pb+{B_VY} < 0 s8', f'expect pb+{B_VX} == 0 s8', 'screenshot shots/05_up.ppm',
  'hold none', 'run 60', 'hold up+right', 'run 2', 'hold up+right+1', 'run 2', f'expect pb+{B_VY} < 0 s8', f'expect pb+{B_VX} > 0 s8', 'screenshot shots/05_diag.ppm', 'hold none', 'run 60',
  'echo -- DOWN+1 switches', 'hold down', 'run 2', 'hold down+1', 'run 2', 'hold none', 'expect cur_weapon == 1 w1')

L('echo == Kindle Coil'); gear(abit['coil']); L('run 30', 'hold 1', 'run 50', 'expect charge_t == 40 w1', 'hold none', 'run 2', 'expect charge_t == 0 w1',
  f'expect pb+{B_BIG} == 1 w1', f'expect pb+{B_DMG} == {C.WEAPONS[0]["dmg"] * 4} w1', 'screenshot shots/06_charge.ppm', 'run 60')

L('echo == Ember Form: not without the gadget', 'poke abilities 0 w1', 'tap down', 'run 2', 'tap down', 'run 4', 'expect ember == 0 w1', 'run 20')
gear(ALL_AB, ALL_WE, 9)
cx, cy = [c for c in find('C') if M.rows[c[1] + 1][c[0]] == '#'][0]
side = -1 if M.rows[cy][cx - 1] == '.' else 1
L(f'echo == cinders crumble clinker at {cx},{cy}'); go(cx + side, cy); calm()
L('tap down', 'run 2', 'tap down', 'run 6', 'expect ember == 1 w1', 'screenshot shots/07_ember.ppm', 'tap 1', 'run 4', f'expect pb+1 == {wid["CINDER"]} w1', 'screenshot shots/07_cinder.ppm', 'run 60',
  f'expect cleared+{((cy << 7) | cx) >> 3} != 0 w1', 'tap up', 'run 4', 'expect ember == 0 w1')

yx, yy = [c for c in find('Y') if M.rows[c[1] + 1][c[0]] == '#' and M.rows[c[1]][c[0] + 1] == '.' and M.rows[c[1]][c[0] + 4] == '.'][0]
L(f'echo == Flint Dash smashes flint at {yx},{yy}'); go(yx + 4, yy); calm()
L('tap left', 'run 3', 'hold left', 'run 2', 'expect dash_t > 0 w1', 'run 24', 'hold none', f'expect cleared+{((yy << 7) | yx) >> 3} != 0 w1', 'run 60')

L('echo == shutters in doorways: seen from either room, and one hit opens both halves')
dead_cells = lambda x, y: [f'expect cleared+{((y << 7) | x) >> 3} != 0 w1']
pairs = [(x, y) for y in range(M.GH) for x in range(16, M.GW, 16) if M.rows[y][x] in 'GY' and M.rows[y][x - 1] == M.rows[y][x] and M.rows[y + 1][x] == '#']
assert len(pairs) >= 4, pairs
for (x, y) in pairs:
    c = M.rows[y][x]
    for side in (-1, 1):                                  # come from the left room, then from the right one
        hx = x - 3 if side < 0 else x + 2
        if any(M.rows[y][i] != '.' for i in range(min(hx, x + side), max(hx, x + side)) if i not in (x - 1, x)): continue
        if any(C.ENEMIES[t - 1]['size'] == 32 and M.room_of(a, b) == M.room_of(hx, y) for a, b, t in M.spawns): continue
        gear(abit['dash'], 1 | 1 << wid['SQUIB'], 9)
        for k in range(3):
            i = ((y - k) << 7 | (x - 1)) >> 3; L(f'poke cleared+{i} 0 w1', f'poke cleared+{i + 1} 0 w1')
        L(f'echo -- {c} at {x},{y} from {W.ROOMS[M.room_of(hx, y)].name}'); go(hx, y); calm()
        face = x - 1 if side < 0 else x                   # the half on this side must be drawn on screen
        tc, tr = face * 2 + 1, y * 2                       # (+1: the leftmost 8 pixels are always blanked)
        ent = M.common_entries[M.MTID[c] - M.NZ][1]; ad = 0x3800 + ((tr % 28) * 32 + tc % 32) * 2
        L(f'expect 0x{ad:X} == {ent & 255} v1', f'poke facing {0 if side < 0 else 1} w1')
        d = 'right' if side < 0 else 'left'
        if (x, y, side) == (pairs[0][0], pairs[0][1], -1): L('screenshot shots/18_shutter.ppm')
        if c == 'G': L(f'poke cur_weapon {wid["SQUIB"]} w1', 'tap 1', 'run 40', 'expect ammo == 8 w1')
        else: L(f'tap {d}', 'run 3', f'hold {d}', 'run 22', 'hold none')
        L(*dead_cells(x, y), *dead_cells(x - 1, y), 'poke invuln 250 w1', f'hold {d}', 'run 130', 'hold none', f'expect cur_room == {M.room_of(x if side < 0 else x - 1, y)} w1', 'run 20')
gear(ALL_AB, ALL_WE, 9)

vx, vy = max(find('V'), key=lambda c: c[1])
L(f'echo == a draft lifts an ember at {vx},{vy}'); go(vx, vy); calm()
L('tap down', 'run 2', 'tap down', 'run 25', f'expect py < {vy * 16 - 40} s16', 'screenshot shots/08_draft.ppm', 'tap up', 'run 30')

L('echo == black water kills; Wick wakes at the last lamp'); gear(ALL_AB & ~abit['oilskin'], 1)
dx, dy = [c for c in find('=') if M.rows[c[1] + 1][c[0]] == '#'][0]
L(f'poke save_x {dx * 16}', f'poke save_y {dy * 16}', 'poke state_timer 1 w1', 'poke game_state 2 w1', 'run 25', f'poke save_x {sx * 16}', f'poke save_y {sy * 16}', 'waituntil game_state == 2 60 w1',
  'run 20', 'screenshot shots/09_dead.ppm', 'waituntil game_state == 1 300 w1', 'run 10', f'expect px == {sx * 16} s16', 'expect hp == hp_max w1'.replace('hp_max', '30'))
L('echo -- but not in an Oilskin'); gear(ALL_AB, 1)
go(dx + 1, dy); L('run 30', 'expect game_state == 1 w1', 'expect hp == 30 w1', 'screenshot shots/09_oilskin.ppm')

L('echo == battery save: lamp, power cycle, continue'); gear(abit['ember'] | abit['puff'], 1 | 1 << wid['SQUIB'], 15)
lx, ly = find('S')[2]; go(lx - 3, ly); calm()
L('poke hp 7 w1', 'hold right', 'run 40', 'hold none', 'run 10', 'expect hp == 30 w1', f'print save_x', 'screenshot shots/10_lamp.ppm', 'reset', 'run 320', 'expect game_state == 0 w1', 'screenshot shots/10_continue.ppm',
  'tap 1', 'waituntil game_state == 1 400 w1', 'run 40', f'expect abilities == {abit["ember"] | abit["puff"]} w1', f'expect weapons_owned == {1 | 1 << wid["SQUIB"]} w1', 'expect ammo_max == 15 w1',
  f'expect px >= {(lx - 1) * 16} s16', f'expect px <= {(lx + 1) * 16} s16', f'expect cleared+{((cy << 7) | cx) >> 3} != 0 w1', 'screenshot shots/10_loaded.ppm',
  'pause', 'run 40', 'screenshot shots/11_map.ppm', 'pause', 'run 40', 'expect game_state == 1 w1')

dead = 0
L('poke boss_dead 0 w1')
def fight(b):
    global dead
    bx, by = [(x, y) for x, y, t in M.spawns if C.ENEMIES[t - 1]['id'] == b['id']][0]
    room = W.ROOMS[M.room_of(bx, by)]; floor = room.y0 + room.H - 2
    drop = next(i for i in C.ITEMS if i.get('drop') == b['id']); ix, iy = find(drop['char'])[0]
    x = next(x for d in range(0, 12) for x in (bx - d, bx + d) if abs(x - ix) > 3 and room.x0 + 4 < x < room.x0 + room.W - 6 and M.rows[floor][x] == '.' and M.rows[floor + 1][x] == '#')
    gear(ALL_AB, ALL_WE, 50); L(f'echo == boss {b["id"]}', f'poke boss_dead {dead} w1'); go(x, floor)
    L('poke hp_max 99 w1', 'poke hp 99 w1', 'poke invuln 250 w1', 'waituntil boss_lock == 1 120 w1', f'expect boss_hp == {b["hp"]} w1', 'waituntil boss_upload == 0 60 w1', 'run 4', 'expect 0x3F04 == 6 v1', 'expect 0x3F05 == 6 v1', 'expect 0x3F06 == 6 v1', 'expect music_track == %d w1' % list(__import__('music').TRACKS).index('BOSS'), 'run 40')
    for k, p in enumerate(b['phases']):                   # let every phase run for a while
        L(f'poke boss_hp {p["hp"]} w1')
        for _ in range(2): L('poke hp 99 w1', 'poke invuln 250 w1', 'run 110')
        L(f'screenshot shots/12_{b["id"].lower()}_{k}.ppm')
    def volley(weapon, n):
        L(f'poke cur_weapon {wid[weapon]} w1')
        for _ in range(n):
            L('poke hp 99 w1', 'poke invuln 250 w1', 'poke ammo 50 w1', 'poke fire_cool 0 w1', 'poke facing 0 w1')
            for s in range(8):                            # park whatever is awake just in front of him
                L(f'poke en+{s * EN + EX} {x * 16 + 30}', f'poke en+{s * EN + EY} {floor * 16 - 20}', f'poke en+{s * EN + 3} 0 w1',
                  f'poke en+{s * EN + EBX} {x * 16 + 30}', f'poke en+{s * EN + EBY} {floor * 16 - 20}')
            L(f'poke px {x * 16}', f'poke py {floor * 16}', 'tap 1', 'run 8')
    if b['weak_to']:
        L('echo -- sparks just clink', 'poke boss_hp 100 w1'); volley('SPARK', 2); L('expect boss_hp == 100 w1')
    L('poke boss_hp 4 w1'); volley('GHOST', 12); dead |= bbit[b['id']]
    L(f'waituntil boss_dead == {dead} 200 w1', 'run 10', 'expect boss_lock == 0 w1')
    n = 'items_got'
    L(f'echo -- its drop: {drop["name"]}', 'poke items_got 5 w1'); L(f'poke px {ix * 16}', f'poke py {iy * 16}')
    if drop['effect'][0] == 'win': return ix, iy
    L('run 45', 'expect items_got == 6 w1', f'screenshot shots/13_{drop["id"].lower()}.ppm', 'tap 1', 'run 30', 'expect game_state == 1 w1')
for b in bosses: h = fight(b)
ex, ey = find('E')[0]
L('echo == the Hearth, the escape, the ending', 'waituntil escape_on == 1 60 w1', 'run 60', 'screenshot shots/14_hearth.ppm', 'tap 1', 'run 60', 'expect game_state == 1 w1', 'expect esc_sec <= 90 w1', 'run 130', 'expect esc_sec < 89 w1', 'screenshot shots/15_escape.ppm',
  'echo -- running out of time starts the climb again', 'poke esc_sec 1 w1', 'waituntil game_state == 2 120 w1', 'waituntil game_state == 1 300 w1', 'expect esc_sec > 85 w1', 'expect escape_on == 1 w1')
go(ex + 4, ey); L('run 30', 'screenshot shots/16_lamp.ppm', 'hold left', 'waituntil game_state == 3 90 w1', 'hold none', 'run 100', 'screenshot shots/17_ending.ppm', 'expectcolors 4', 'run 60', 'tap 1', 'run 320', 'expect game_state == 0 w1',
  'expectpace 0', 'spmin')
open(os.path.join(HERE, 'features.txt'), 'w').write('\n'.join(out) + '\n'); print(f'tests/features.txt: {len(out)} lines')
