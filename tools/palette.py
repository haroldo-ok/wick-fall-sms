"""Palettes (SMS colours are 2 bits per channel: rgb(r, g, b) with 0..3).

Background: 16 colours. 0-7 and 14-15 are the same everywhere (blocks, items
and text rely on them); 8-13 belong to the ZONE and change at zone doors.
"""
def rgb(r, g, b): return r | (g << 2) | (b << 4)

#        black         white         dk grey       lt grey
COMMON = [rgb(0,0,0), rgb(3,3,3), rgb(1,1,1), rgb(2,2,2),
#        ember red     yellow        blue          green
          rgb(3,1,0), rgb(3,3,0), rgb(0,1,3), rgb(0,2,0)]
WATER = [rgb(0,1,2), rgb(0,2,3)]               # 14, 15: swapped to make water shimmer

#   8 stone dark  9 stone mid   10 stone light 11 trim        12 backdrop    13 backdrop light
ZONE_COLS = {
    'G': [rgb(0,1,1), rgb(1,2,2), rgb(2,3,3), rgb(1,2,0), rgb(0,0,1), rgb(0,1,1)],   # Gutters
    'K': [rgb(1,1,0), rgb(2,1,0), rgb(3,2,1), rgb(3,2,0), rgb(1,0,0), rgb(1,1,0)],   # Clockworks
    'J': [rgb(1,0,1), rgb(2,1,1), rgb(3,2,2), rgb(1,3,0), rgb(0,1,0), rgb(0,1,1)],   # Glasshouse
    'C': [rgb(0,0,2), rgb(1,1,3), rgb(1,2,3), rgb(2,3,3), rgb(0,0,1), rgb(0,1,2)],   # Cisterns
    'F': [rgb(1,0,0), rgb(1,1,1), rgb(2,2,2), rgb(3,1,0), rgb(1,0,0), rgb(2,0,0)],   # Foundry
    'N': [rgb(1,0,1), rgb(1,0,2), rgb(2,1,3), rgb(3,2,3), rgb(0,0,1), rgb(1,0,1)],   # Nightwell
}
def zone_pal(z): return COMMON + ZONE_COLS[z] + WATER
BG_PAL = zone_pal('G')

# sprites: 0 clear 1 white 2 black 3 dk grey 4 lt grey 5 yellow 6 orange 7 red
#          8 umber 9 brass a pale brass b deep teal c teal d ice e violet f pink
SPR_PAL = [rgb(0,0,0), rgb(3,3,3), rgb(0,0,0), rgb(1,1,1), rgb(2,2,2), rgb(3,3,0), rgb(3,1,0), rgb(2,0,0),
           rgb(1,1,0), rgb(2,1,0), rgb(3,2,1), rgb(0,1,1), rgb(0,2,2), rgb(2,3,3), rgb(1,0,2), rgb(3,1,2)]
