"""Writes tests/speed.txt: game updates per 60 frames in each boss phase and in
the busiest spot of every room. 60 = full speed."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import content as C, mapgen as M, world as W
o = ['symbols wickfall.noi', 'run 300', 'tap 1', 'run 440', 'tap 1', 'waituntil game_state == 1 400 w1', 'run 30', 'poke abilities 127 w1', 'poke weapons_owned 63 w1', 'poke hp_max 99 w1']
def go(x, y): o.extend([f'poke save_x {x * 16}', f'poke save_y {y * 16}', 'poke state_timer 1 w1', 'poke game_state 2 w1', 'waituntil game_state == 1 60 w1', 'poke upd_ct 0 w1', 'waituntil upd_ct > 12 120 w1'])
def rate(label, n=1):
    for _ in range(n): o.extend(['poke hp 99 w1', 'poke invuln 250 w1', 'poke upd_ct 0 w1', 'run 60', f'echo RATE {label}', 'print upd_ct w1'])
for i, r in enumerate(W.ROOMS):
    mine = [s for s in M.spawns if M.room_of(s[0], s[1]) == i]
    if not mine or any(C.ENEMIES[t - 1]['size'] == 32 for _, _, t in mine): continue
    best = max(((sum(abs(x - a) < 10 and abs(y - b) < 8 for a, b, _ in mine), x, y) for y in range(r.y0 + 1, r.y0 + r.H - 1) for x in range(r.x0 + 2, r.x0 + r.W - 2)
                if M.rows[y][x] == '.' and M.rows[y - 1][x] == '.' and M.rows[y + 1][x] == '#'), default=None)
    if best: go(best[1], best[2]); o.append('run 40'); rate(f'{r.name} ({best[0]} near)', 2)
for b in [e for e in C.ENEMIES if e['size'] == 32]:
    bx, by = [(x, y) for x, y, t in M.spawns if C.ENEMIES[t - 1]['id'] == b['id']][0]; r = W.ROOMS[M.room_of(bx, by)]; fy = r.y0 + r.H - 2
    x = next(x for d in range(3, 12) for x in (bx - d, bx + d) if r.x0 + 3 < x < r.x0 + r.W - 5 and M.rows[fy][x] == "." and M.rows[fy + 1][x] in "#-")
    go(x, fy); o.extend(['waituntil boss_lock == 1 120 w1', 'run 40'])
    for k, p in enumerate(b['phases']): o.append(f'poke boss_hp {p["hp"]} w1'); rate(f'{b["id"]} phase {k}', 4)
open(os.path.join(HERE, 'speed.txt'), 'w').write('\n'.join(o) + '\n')
