#!/usr/bin/env python3
"""Verify the streamed nametable against the world map.

usage: check_scroll.py wickfall.noi state.bin [state2.bin ...]
Reads smstest state dumps (VRAM 16K | CRAM 32 | VDP regs 16 | RAM 8K) and
checks that every visible tile holds exactly what the map and the current
zone's metatile table (in RAM) say it should. Cells that can change at run time
(blocks, items, gates) are skipped: the replay grants gadgets behind the game's
back, so those may legitimately be waiting for a repaint.
"""
import os, re, sys
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')
D = {k: int(v) for k, v in re.findall(r'#define (\w+) (\d+)', open(os.path.join(SRC, 'gen.h')).read())}
wmap = [int(v) for v in re.search(r'world_map\[\d+\] = \{(.*?)\};', open(os.path.join(SRC, 'bank3.c')).read(), re.S).group(1).replace('\n', '').split(',') if v.strip()]
S = {}
for line in open(sys.argv[1]):
    q = line.split()
    if len(q) == 3 and q[0] == 'DEF': S[q[1].lstrip('_')] = int(q[2], 16)
total = bad = views = 0
for f in sys.argv[2:]:
    d = open(f, 'rb').read(); vram, regs, ram = d[:16384], d[16416:16432], d[16432:]
    if not regs[1] & 0x40: continue                       # display off: a page or a repaint
    r16 = lambda n: int.from_bytes(ram[S[n] - 0xC000:S[n] - 0xC000 + 2], 'little')
    cx0, cy0 = r16('vram_cam_x'), r16('vram_cam_y'); mt = S['meta_tiles'] - 0xC000
    views += 1
    for sy in range(0, 192, 8):
        for sx in range(8, 256, 8):
            for o in (0, 7):
                wx, wy = cx0 + sx + o, cy0 + sy + o
                tc, tr = wx >> 3, wy >> 3; m = wmap[(tr >> 1) * D['WORLD_W'] + (tc >> 1)]
                if m >= D['MT_SPECIAL']: continue
                k = mt + m * 8 + (tr & 1) * 4 + (tc & 1) * 2; exp = ram[k] | ram[k + 1] << 8
                a = 0x3800 + ((tr % 28) * 32 + (tc & 31)) * 2; got = vram[a] | vram[a + 1] << 8
                total += 1
                if got != exp:
                    bad += 1
                    if bad < 6: print(f'  {f}: world tile {tc},{tr}: VRAM {got:#x}, map {exp:#x}')
print(f'scrolling: {views} views, {total} tile checks, {bad} wrong')
sys.exit(bad > 0 or views < 20)
