/* ===========================================================================
 * screens.c - full-screen pages: title, story, item found, pause map, ending.
 *
 * This file is CODE IN A ROM BANK: it is linked into bank PAGE_BANK with its
 * text (pagetext.c) and the pause map (pagedata.c), and runs from slot 2.
 * Call these through PAGE(...) in game.h. While a page runs, the world map is
 * not mapped: use only RAM, fixed-ROM data and the loaders in world.c.
 * Coordinates are 8x8 characters: 32 columns x 24 rows.
 * ======================================================================== */
#include "game.h"

#define WHITE_TILE 0
static void print_num(unsigned char x, unsigned char y, unsigned int v, unsigned char digits) {
    char s[6];
    s[digits] = 0;
    while (digits) { s[--digits] = '0' + v % 10; v /= 10; }
    SMS_printatXY(x, y, s);
}
static unsigned char slen(const char *s) { unsigned char n = 0; while (s[n]) n++; return n; }
static void print_mid(unsigned char y, const char *s) { SMS_printatXY(16 - (slen(s) >> 1), y, s); }
static void draw_metatile_at(unsigned char x, unsigned char y, unsigned char m) {
    const unsigned int *t = &meta_tiles[(unsigned int)m << 2];
    SMS_setTileatXY(x, y, t[0]); SMS_setTileatXY(x + 1, y, t[1]);
    SMS_setTileatXY(x, y + 1, t[2]); SMS_setTileatXY(x + 1, y + 1, t[3]);
}

/* ------------------------------------------------------------------ title */
unsigned char title_page(void) {
    unsigned char have = save_exists(), sel = have, idle = 0;
    screen_off();
    SMS_VDPturnOffFeature(VDPFEATURE_LEFTCOLBLANK);
    load_title_gfx();
    SMS_printatXY(3, 17, "2 JUMP  1 FIRE  UP AIMS HIGH");
    SMS_printatXY(5, 18, "PAUSE: MAP AND GADGETS");
    if (have) { SMS_printatXY(13, 20, "CONTINUE"); SMS_printatXY(13, 22, "NEW GAME"); }
    else SMS_printatXY(10, 21, "PRESS 1 OR 2");
    SMS_loadBGPalette(title_palette);
    SMS_displayOn();
    for (;;) {
        frame_tick(); rnd(); idle++;
        if (have) {
            if (pressed & (PORT_A_KEY_UP | PORT_A_KEY_DOWN)) { sel ^= 1; sfx(SFX_SHOOT); }
            SMS_printatXY(11, 20, sel ? ">" : " "); SMS_printatXY(11, 22, sel ? " " : ">");
        } else if ((idle & 31) == 0) SMS_printatXY(10, 21, (idle & 32) ? "PRESS 1 OR 2" : "            ");
        if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) return sel;
    }
}
void story_page(void) {
    unsigned char i, t;
    screen_off();
    SMS_loadBGPalette(title_palette);
    SMS_displayOn();
    for (i = 0; i < STORY_LINES; i++) {        /* a line at a time; a button skips ahead */
        SMS_printatXY(story_text[i].x, story_text[i].y, story_text[i].s);
        for (t = 0; t < 45; t++) { frame_tick(); if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) { t = 45; break; } }
        if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) return;
    }
    SMS_printatXY(10, 20, "PRESS 1 OR 2");
    wait_button(10);
}

/* ------------------------------------------------------------------ item found */
void item_page(unsigned char m) {
    unsigned char k = m - MT_FIRST_ITEM;
    screen_off();
    draw_metatile_at(15, 6, m);
    print_mid(10, item_name[k]);
    print_mid(13, item_line1[k]);
    print_mid(14, item_line2[k]);
    if (item_effect[k] != FX_WIN) {
        print_num(9, 18, items_got, 2); SMS_printatXY(11, 18, " OF "); print_num(15, 18, TOTAL_ITEMS, 2); SMS_printatXY(17, 18, " FOUND");
    } else {
        SMS_printatXY(8, 18, "GET OUT IN"); print_num(19, 18, ESCAPE_SECONDS, 2); SMS_printatXY(21, 18, " SECONDS");
    }
    SMS_displayOn();
    sfx(SFX_SAVE);
    wait_button(30);
}

/* ------------------------------------------------------------------ pause map */
void map_page(void) {
    unsigned char mx, my, blink = 0, gy = 8, sx, sy;
    const unsigned char *q = map_quads;
    unsigned char i;
    int y;
    screen_off();
    print_mid(1, zone_name[cur_zone]);
    for (my = 0; my < GRID_H * 2; my++) {      /* 2x2 characters per screen */
        SMS_setNextTileatXY(1, my + 3);
        for (mx = 0; mx < GRID_W * 2; mx++, q++) {
            unsigned char s = (my >> 1) * GRID_W + (mx >> 1);
            SMS_setTile((explored[s >> 3] & bitm[s & 7]) ? map_tiles[*q] : 0);
        }
    }
    SMS_printatXY(19, 3, "TIME");  print_num(25, 3, play_seconds / 60, 2); SMS_printatXY(27, 3, ":"); print_num(28, 3, play_seconds % 60, 2);
    SMS_printatXY(19, 4, "FOUND"); print_num(25, 4, items_got, 2); SMS_printatXY(27, 4, "/"); print_num(28, 4, TOTAL_ITEMS, 2);
    SMS_printatXY(19, 5, "FLAME"); print_num(25, 5, hp, 2); SMS_printatXY(27, 5, "/"); print_num(28, 5, hp_max, 2);
    if (ammo_max) { SMS_printatXY(19, 6, "SQUIB"); print_num(25, 6, ammo, 2); SMS_printatXY(27, 6, "/"); print_num(28, 6, ammo_max, 2); }
    for (i = 0; i < NUM_ITEM_KINDS; i++) {     /* what he carries, straight from the item table */
        unsigned char e = item_effect[i], a = item_arg[i];
        if (!((e == FX_WEAPON && (weapons_owned & bitm[a])) || (e == FX_ABILITY && (abilities & a)))) continue;
        if (e == FX_WEAPON && a == cur_weapon) SMS_printatXY(18, gy, ">");
        SMS_printatXY(19, gy++, item_name[i]);
    }
    SMS_displayOn();
    sx = (((unsigned int)(px + 8) >> 7) << 3) + 16;
    for (sy = 3 * 8 - 5, y = py + 8; y >= 96; y -= 96) sy += 8;
    for (;;) {                                 /* blink Wick's position */
        SMS_initSprites();
        if ((++blink >> 3) & 1) SMS_addSprite(sx, sy, S_EICON);
        SMS_finalizeSprites();
        frame_tick();
        SMS_copySpritestoSAT();
        if (SMS_queryPauseRequested()) { SMS_resetPauseRequest(); break; }
        if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) break;
    }
}

/* ------------------------------------------------------------------ ending */
void win_page(void) {
    unsigned int pct = (unsigned int)items_got * 100 / TOTAL_ITEMS;
    unsigned char i;
    screen_off();
    draw_metatile_at(15, 2, MT_FIRST_ITEM + NUM_ITEM_KINDS - 1);
    for (i = 0; i < ENDING_LINES; i++) SMS_printatXY(ending_text[i].x, ending_text[i].y, ending_text[i].s);
    SMS_printatXY(9, 14, "TIME");
    print_num(16, 14, play_seconds / 60 > 99 ? 99 : play_seconds / 60, 2); SMS_printatXY(18, 14, ":");
    print_num(19, 14, play_seconds % 60, 2);
    SMS_printatXY(9, 15, "FOUND"); print_num(16, 15, items_got, 2); SMS_printatXY(18, 15, "/");
    print_num(19, 15, TOTAL_ITEMS, 2);
    print_num(15, 17, pct, 3); SMS_printatXY(18, 17, "%");
    if (pct == 100) print_mid(19, ending_perfect);
    print_mid(22, "PRESS 1 OR 2");
    SMS_displayOn();
    music_track = TRK_TITLE; music_on = 1; music_restart = 1;
    wait_button(90);
}
