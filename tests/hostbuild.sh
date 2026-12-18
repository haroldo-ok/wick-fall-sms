#!/bin/sh
# builds tests/explore from the game's own sources, with int turned into 16 bits
set -e
cd "$(dirname "$0")/.."
D=build/host; mkdir -p $D
for f in game.h gen.h content.h config.h player.c world.c fixed.c content.c bank3.c; do
  sed -E 's/\bunsigned int\b/uint16_t/g; s/\bint\b/int16_t/g' src/$f > $D/$f
done
sed -i '1i #include <stdint.h>' $D/*.c $D/gen.h $D/content.h
# prop_at is Z80 assembly in the game; this is the C it stands for (see world.c)
python3 - "$D/world.c" <<'P'
import re, sys
s = open(sys.argv[1]).read()
a = s.index('unsigned char prop_at('); b = s.index('unsigned char solid_at(')
s = s[:a] + '''unsigned char prop_at(int16_t x, int16_t y) {
    unsigned char cx, cy, m;
    if ((uint16_t)x >= WORLD_PW || (uint16_t)y >= WORLD_PH) return P_SOLID;
    cx = x >> 4; cy = y >> 4; m = world_map[cy * 128 + cx];
    if (m >= MT_SPECIAL) m = mt_at(cx, cy);
    return mt_prop[m];
}
''' + s[b:]
s = s.replace('(const ZoneHeader *)0x8000', '&zone0')
s += '\nconst ZoneHeader zone0; const unsigned int dummy_; const unsigned char common_bg[1], spr_tiles[1], title_bg[1]; const uint16_t common_runs[3], title_nt[1];\n'
open(sys.argv[1], 'w').write(s)
P
gcc -O3 -march=native -w -Itests/host -I$D tests/explore.c $D/player.c $D/world.c $D/fixed.c $D/content.c $D/bank3.c -o $D/explore
