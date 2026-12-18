# Modding Wickfall

Most changes touch one file. `make` rebuilds everything and checks that the world can still be finished;
`make test` proves it on the ROM.

| I want to change... | Edit |
|---|---|
| Weapons, gadgets' text, enemies, bosses, story | `tools/content.py` (data tables; each field is documented there) |
| Rooms, doors, item and enemy placement | `tools/world.py` (legend and carving tools at the top) |
| Jump height, speeds, timers, charge, escape time | `src/config.h` |
| Zone tilesets, blocks, item icons | `tools/art_tiles.py` |
| Wick, enemies, bosses, shots | `tools/art_sprites.py` |
| Palettes (6 colours per zone are free) | `tools/palette.py` |
| Title picture and logo | `tools/art_title.py` |
| Music | `tools/music.py` |
| Sound effects | `src/sound.c`, `sfx_frame()` |

Files in `src/` that start with "generated" are rewritten by `tools/gen.py`.

## Recipes

**Add an enemy.** Add an `enemy(...)` row before the bosses in `content.py` (pick a *move* and an *attack*), give it an unused
letter, draw two 16×16 frames in `art_sprites.py`, then `put` the letter in a room. A zone can hold about 12 enemy frames.

**Add a room.** Every screen of the 8×10 grid belongs to a room, so resize or split one: `room(name, sx, sy, w, h, zone)`, then
`hdoor` / `vdoor` to join it to its neighbours. Wick is two cells tall: leave 2+ cells of height, or exactly 1 for an ember crawl.

**Jump budget**, in cells: 2 up normally, 3 with the Mainspring, 4 with the Puff Valve; about 3 across. Don't put the last ledge
under a solid ceiling. `make` uses a coarse model; `make test` uses the real physics and is the one to trust.

**Add a zone.** A letter in `ZONES` and a name in `ZONE_NAMES` (`world.py`), six colours in `palette.py`, the `<letter>_*` functions in
`art_tiles.py`, a tune, an entry in `zone_music()` and one more bank in the `Makefile`.

**Change the progression.** Update `STAGES` in `tools/validate.py` and the `stage[]` table in `tests/explore.c`.

## Limits

| Resource | Limit | Now |
|---|---|---|
| Fixed ROM (code, banks 0–1) | 32 KB | about 90% |
| Background tiles per zone | 180 | 59–89 |
| Metatiles | 128 | 74 |
| Sprite tiles | 192 | 144 |
| Sprites on a scanline | 8 | the HUD uses up to 7 |
| Awake enemies / their shots / yours | 8 / 10 / 6 | `config.h` |

## Traps worth knowing

* `ihx2sms` numbers banks by **link order**, not address: keep them in order in the `Makefile`.
* SDCC 4.2 and `SMS_addSprite`: the header says DE is preserved, but an argument travels in DE. Use `PUT1` / `PUT4` in `render.c`.
* Page code (`screens.c`) runs from slot 2, so the world map isn't mapped while it runs.
* Cartridge RAM also sits in slot 2: `save.c` turns interrupts off while it is visible, because the music interrupt maps banks there.
