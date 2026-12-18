"""World validation: a coarse reachability model that checks the gadgets unlock
in order, that nothing soft-locks, and that everything can be reached.

Model, in 16 px cells. Wick is two cells tall: the cell he stands in and the one
above must be free - unless he has the Ember Form, which fits in one. A jump
rises 2 cells (3 with the Mainspring), the Puff Valve adds a second jump, Soot
Hooks climb any wall, an ember hops 1 cell and rides drafts straight up.
"""
import content
from mapgen import *

BREAKERS = {b: {w['id'].lower() for w in content.WEAPONS if b in w['breaks']} for b in 'BRGC'}

def reach(st, ab):
    J = 3 if 'spring' in ab else 2
    ember, puff, hooks, oil, esc = ('ember' in ab), ('puff' in ab), ('hooks' in ab), ('oilskin' in ab), ('escape' in ab)
    def solid_c(c):
        if c == '#': return True
        if c in 'BRGC': return not (BREAKERS[c] & ab)
        return (c == 'Y' and 'dash' not in ab) or (c == 'D' and 'key' not in ab) or (c == 'X' and not esc)
    S = [[solid_c(c) for c in row] for row in rows]
    F = [[not S[y][x] and c != '^' and (c not in '~=' or oil) for x, c in enumerate(row)] for y, row in enumerate(rows)]
    def free(x, y): return 0 <= x < GW and 0 <= y < GH and F[y][x]
    def tall(x, y): return free(x, y) and free(x, y - 1)
    def fit(x, y): return free(x, y) and (ember or free(x, y - 1))
    def ground(x, y):
        if y + 1 >= GH or S[y + 1][x]: return True
        b = rows[y + 1][x]
        return b == '-' or (b == 'H' and rows[y][x] != 'H')
    seen, stack, cells = set(), [(st[0], st[1], 0, 0, 1)], set()
    while stack:
        s = stack.pop()
        if s in seen: continue
        seen.add(s); x, y, rise, drift, air = s
        cells.add((x, y)); t = tall(x, y); c = rows[y][x]; nx = []
        if c == 'H' or (ch(x, y + 1) == 'H' and rise == 0):
            for dy in (-1, 1):
                if fit(x, y + dy) and 'H' in (ch(x, y + dy), c): nx.append((x, y + dy, 0, 0, 1))
        if ember and (c == 'V' or (c == 'W' and esc)) and free(x, y - 1): nx.append((x, y - 1, 1, 3, air))
        if hooks and t and (not free(x - 1, y) and S[y][x - 1] or not free(x + 1, y) and x + 1 < GW and S[y][x + 1]) and fit(x, y - 1):
            nx.append((x, y - 1, 1, 2, 1))
        if rise == 0 and ground(x, y):
            j = J if t else 1
            for dx in (-1, 1):
                if fit(x + dx, y): nx.append((x + dx, y, 0, 0, 1))
                if fit(x + dx, y) and fit(x + dx, y - 1): nx.append((x + dx, y - 1, j - 1, 2, 1))
            if fit(x, y - 1): nx.append((x, y - 1, j - 1, 3, 1))
            if ch(x, y + 1) == '-' and fit(x, y + 1): nx.append((x, y + 1, 0, 1, 1))
        else:
            if rise > 0 and fit(x, y - 1): nx.append((x, y - 1, rise - 1, drift, air))
            if drift > 0:
                for dx in (-1, 1):
                    if fit(x + dx, y): nx.append((x + dx, y, rise, drift - 1, air))
            if puff and t and air and fit(x, y - 1): nx.append((x, y - 1, J - 1, 3, 0))
            if rise == 0 or not fit(x, y - 1):
                if fit(x, y + 1): nx.append((x, y + 1, 0, max(drift, 1), air))
                for dx in (-1, 1):
                    if fit(x + dx, y + 1) and fit(x + dx, y): nx.append((x + dx, y + 1, 0, max(drift - 1, 0), air))
                if ground(x, y): nx.append((x, y, 0, 0, 1))
        stack.extend(n for n in nx if n not in seen)
    return cells

def find(c): return [(x, y) for y in range(GH) for x in range(GW) if rows[y][x] == c]
STAGES = [('ember', '1'), ('squib', '2'), ('puff', '4'), ('cinder', '3'), ('hooks', '6'), ('dash', '8'),
          ('oilskin', '0'), ('lance', 'A'), ('key', '!'), ('ghost', '*'), ('final', '@')]
OPTIONAL = {'fan': '5', 'coil': '7', 'spring': '9'}
WANT_LOCKED = {'ember': set()}                              # (see the "also early" report)

def doorways_honest():
    """nothing may block a doorway from the far side, where the camera can't show it"""
    ok, block = True, set('#' + W.SHUTTERS)
    for y in range(GH):
        for x in range(W.SW, GW, W.SW):
            a, b = rows[y][x - 1], rows[y][x]
            if room_of(x - 1, y) == room_of(x, y) or 'I' in (a, b): continue     # portcullises only show in boss fights
            if a != b and (a in block or b in block):
                print(f'  HIDDEN WALL at {x},{y}: {a!r} in {W.ROOMS[room_of(x - 1, y)].name}, {b!r} in {W.ROOMS[room_of(x, y)].name}'); ok = False
    return ok

def validate_world(fast=False):
    if not doorways_honest(): return False
    if fast: return True
    ab, ok = {'spark'}, True
    for i, (name, letter) in enumerate(STAGES):
        r = reach(start, ab); tg = find(letter)
        got = any(t in r for t in tg)
        early = [n for n, l in STAGES[i + 1:] if any(t in r for t in find(l))]
        opt = [n for n, l in OPTIONAL.items() if any(t in r for t in find(l))]
        print(f'  with {len(ab):2} gadgets -> {name:8}: {"yes" if got else "NO"}  cells {len(r):5}'
              + (f'  early: {early}' if early else '') + (f'  side items: {opt}' if opt else ''))
        if not got: return False
        gain = ab | {name}
        if name != 'final':
            samp = sorted(r)[::max(1, len(r) // 14)] + tg
            for cell in samp:
                if start not in reach(cell, gain if cell in tg else ab):
                    print('    SOFTLOCK from', cell, 'in', W.ROOMS[room_of(*cell)].name, 'with', sorted(ab)); ok = False; break
        ab.add(name)
    allr = reach(start, ab | set(OPTIONAL))
    for c in ITEM_CHARS + 'S':
        for t in find(c):
            if t not in allr: print('  unreachable', c, t, W.ROOMS[room_of(*t)].name); ok = False
    home = reach(find('@')[0], ab | {'escape'})
    if find('E')[0] not in home: print('  the escape route is blocked'); ok = False
    if ok: print(f'world OK: {len(STAGES)} stages in order, no softlocks found, every item reachable, escape route open')
    return ok
