/* ===========================================================================
 * world.c - the map, rooms and zones, the camera and the scrolling nametable.
 *
 * The world map (bank 3) is WORLD_W x WORLD_H metatiles of 16x16 px, carved
 * into ROOMS (rectangles of whole screens). The camera never leaves the current
 * room. Each room belongs to a ZONE; a zone bank holds that zone's palette, its
 * drawing of every metatile, its tiles and its enemies' sprites. load_zone()
 * copies the metatile table to RAM so the streaming code can run with the map
 * bank mapped.
 *
 * Things that change at run time sit on top of the map (see mt_at):
 *   cleared[]   one bit per cell: broken blocks and collected items
 *   boss_lock   portcullises      escape_on   flood gates, escape drafts
 *   AB_KEY      the Hearth door   boss_dead   boss drops
 *
 * Scrolling: the VDP nametable is 32x28 tiles and is used as a ring buffer.
 * Each frame the camera moves at most CAM_MAX_STEP px, so at most one new
 * tile column and one tile row are needed. They are built into RAM buffers
 * here (update_camera) and copied in VBlank (stream_vblank).
 * ======================================================================== */
#include "game.h"

unsigned char cleared[WORLD_W * WORLD_H / 8];
unsigned char explored[GRID_W * GRID_H / 8];
unsigned int meta_tiles[NUM_MT * 4];
unsigned char frame_tile[NUM_FRAMES];
unsigned char zone_palette[16];
unsigned char cur_room, cur_zone, boss_lock;
int room_l, room_t, room_r, room_b;

int cam_x, cam_y;
unsigned char cam_moved;                                 /* did the last update_camera move it? */
unsigned char col_lo, row_lo, row_lo_slot, vscroll;      /* tile column/row range held in VRAM */
unsigned char col_pending, row_pending, pend_col, pend_row, pend_row_slot;
unsigned int colbuf[28];
unsigned int rowbuf[32];
#define REDRAW_MAX 16
unsigned char redraw_x[REDRAW_MAX], redraw_y[REDRAW_MAX], redraw_n;
int vram_cam_x, vram_cam_y;      /* camera the nametable currently reflects (tests read it) */

/* ------------------------------------------------------------------ map lookups */
unsigned char mt_at(unsigned char cx, unsigned char cy) {
    unsigned int i = ((unsigned int)cy << 7) | cx;
    unsigned char m = world_map[i];
    if (m >= MT_SPECIAL) {
        unsigned char hidden = cleared[i >> 3] & bitm[i & 7];
        if (m >= MT_FIRST_ITEM) {                 /* boss drops stay hidden until the boss falls */
            unsigned char need = item_drop[m - MT_FIRST_ITEM];
            if (need && !(boss_dead & need)) hidden = 1;
        }
        else if (m == MT_DOOR) hidden = HAS(AB_KEY);
        else if (m == MT_GATE) hidden = !boss_lock;
        else if (m == MT_FLOOD) hidden = escape_on;
        else if (m == MT_ESCDRAFT) hidden = !escape_on;
        if (hidden) return MT_BG0 + ((cy & 1) << 1) + (cx & 1);
    }
    return m;
}

/* prop_at(x, y): the tile property (P_*) at a world pixel; outside the world
 * is solid. It is the hottest function in the game (dozens of calls a
 * frame), so it is hand-written Z80. It does exactly this:
 *
 *     if ((unsigned)x >= WORLD_PW || (unsigned)y >= WORLD_PH) return P_SOLID;
 *     cx = x >> 4;  cy = y >> 4;
 *     m = world_map[cy * 128 + cx];
 *     if (m >= MT_SPECIAL) m = mt_at(cx, cy);
 *     return mt_prop[m];
 *
 * (sdcccall(1): x arrives in HL, y in DE, the result goes back in A.)      */
#if WORLD_W != 128 || WORLD_PW != 2048 || WORLD_PH > 4095
#error "prop_at assumes a 128-cell-wide world (2048 px) under 4096 px tall"
#endif
unsigned char prop_at(int x, int y) __naked {
    (void)x; (void)y;
    __asm
        ld      a, h                ; x >= 2048 (or negative)?  -> solid
        cp      #8
        jr      nc, 00090$
        ld      a, e                ; y >= WORLD_PH (or negative)?  -> solid
        sub     a, #<(WORLD_PH)
        ld      a, d
        sbc     a, #>(WORLD_PH)
        jr      nc, 00090$
        ; c = cx = x >> 4
        ld      a, l
        rrca
        rrca
        rrca
        rrca
        and     a, #0x0f
        ld      c, a
        ld      a, h
        add     a, a
        add     a, a
        add     a, a
        add     a, a
        or      a, c
        ld      c, a
        ; b = cy = y >> 4
        ld      a, e
        rrca
        rrca
        rrca
        rrca
        and     a, #0x0f
        ld      b, a
        ld      a, d
        add     a, a
        add     a, a
        add     a, a
        add     a, a
        or      a, b
        ld      b, a
        ; hl = world_map + cy * 128 + cx
        srl     a                   ; a = cy >> 1 (high byte of the offset)
        ld      h, a
        ld      a, b
        rrca                        ; bit 0 of cy -> bit 7
        and     a, #0x80
        or      a, c
        ld      l, a
        ld      de, #_world_map
        add     hl, de
        ld      a, (hl)             ; a = metatile
        cp      a, #MT_SPECIAL
        jr      c, 00080$
        ld      l, b                ; special cell: a = mt_at(cx, cy)
        ld      a, c
        call    _mt_at
00080$:
        ld      e, a                ; return mt_prop[a]
        ld      d, #0
        ld      hl, #_mt_prop
        add     hl, de
        ld      a, (hl)
        ret
00090$:
        ld      a, #P_SOLID
        ret
    __endasm;
}

unsigned char solid_at(int x, int y) { unsigned char p = prop_at(x, y); return IS_SOLID(p); }

/* ------------------------------------------------------------------ rooms */
unsigned char room_at(int x, int y) {
    unsigned char sx = (unsigned int)x >> 8, sy = 0;
    if (sx >= GRID_W) sx = x < 0 ? 0 : GRID_W - 1;
    if (y < 0) y = 0;
    while (y >= 192) { y -= 192; sy++; }
    if (sy >= GRID_H) sy = GRID_H - 1;
    return room_grid[(sy << 3) + sx];
}
void set_room(unsigned char r) {
    const Room *q = &rooms[r];
    cur_room = r;
    room_l = (int)q->sx << 8; room_r = room_l + ((int)q->w << 8);
    room_t = (int)q->sy * 192; room_b = room_t + (int)q->h * 192;
}

/* ------------------------------------------------------------------ streaming */
static unsigned int tile_entry(unsigned char tc, unsigned char tr) {
    unsigned char m = mt_at(tc >> 1, tr >> 1);
    return meta_tiles[((unsigned int)m << 2) + ((tr & 1) << 1) + (tc & 1)];
}
/* the column / row builders walk the map with a pointer instead of calling
 * tile_entry() per tile (same result, several times faster) */
static void build_col(unsigned char c) {
    unsigned char k, slot = row_lo_slot, r = row_lo, cx = c >> 1;
    const unsigned int *mt = meta_tiles + (c & 1);
    const unsigned char *p = &world_map[((unsigned int)(r >> 1) << 7) | cx];
    for (k = 0; k < 28; k++) {
        unsigned char m = *p;
        if (m >= MT_SPECIAL) m = mt_at(cx, r >> 1);
        colbuf[slot] = mt[((unsigned int)m << 2) + ((r & 1) << 1)];
        if (r & 1) p += WORLD_W;
        r++; if (++slot == 28) slot = 0;
    }
}
static void build_row(unsigned char r) {
    unsigned char k, c = col_lo, cy = r >> 1;
    const unsigned int *mt = meta_tiles + ((r & 1) << 1);
    const unsigned char *p = &world_map[((unsigned int)cy << 7) | (c >> 1)];
    for (k = 0; k < 32; k++) {
        unsigned char m = *p;
        if (m >= MT_SPECIAL) m = mt_at(c >> 1, cy);
        rowbuf[c & 31] = mt[((unsigned int)m << 2) + (c & 1)];
        if (c & 1) p++;
        c++;
    }
}
static void write_col(unsigned char c) { SMS_loadTileMapColumnatAddr(XYtoADDR(c & 31, 0), colbuf, 28); }
static void write_row(unsigned char slot) { SMS_loadTileMap(0, slot, rowbuf, 64); }

static int want_x, want_y;
static void clamp_want(void) {
    if (want_x < room_l) want_x = room_l;
    if (want_x > room_r - 256) want_x = room_r - 256;
    if (want_y < room_t) want_y = room_t;
    if (want_y > room_b - 192) want_y = room_b - 192;
}
void center_camera(void) {
    want_x = px - 120; want_y = py - 104; clamp_want();
    cam_x = want_x; cam_y = want_y;
}
static void set_ranges(void) {
    unsigned int c = (cam_x + 8) >> 3;
    if (c > WORLD_W * 2 - 32) c = WORLD_W * 2 - 32;
    col_lo = c;
    c = (unsigned int)cam_y >> 3;
    if (c > WORLD_H * 2 - 28) c = WORLD_H * 2 - 28;
    row_lo = c;
    row_lo_slot = row_lo % 28;
    vscroll = cam_y % 224;
}

void full_redraw(void) {
    unsigned char k, r;
    set_ranges();
    for (k = 0; k < 28; k++) {
        r = row_lo + k;
        build_row(r);
        write_row(r % 28);
    }
    col_pending = row_pending = 0; redraw_n = 0;
    vram_cam_x = cam_x; vram_cam_y = cam_y;
    SMS_setBGScrollX((unsigned char)(0 - cam_x));
    SMS_setBGScrollY(vscroll);
}

/* follow the player inside a dead zone, then queue the tiles that came into
 * view. The target is clamped to the room first and the step second, so after a
 * room change the same code glides the view through the doorway. */
void update_camera(void) {
    int d, oy = cam_y, ox = cam_x;
    int rx = px - cam_x, ry = py - cam_y;
    want_x = cam_x; want_y = cam_y;
    if (rx > CAM_RIGHT) want_x = px - CAM_RIGHT; else if (rx < CAM_LEFT) want_x = px - CAM_LEFT;
    if (ry > CAM_BOTTOM) want_y = py - CAM_BOTTOM; else if (ry < CAM_TOP) want_y = py - CAM_TOP;
    clamp_want();
    d = want_x - cam_x; if (d > CAM_MAX_STEP) d = CAM_MAX_STEP; if (d < -CAM_MAX_STEP) d = -CAM_MAX_STEP; cam_x += d;
    d = want_y - cam_y; if (d > CAM_MAX_STEP) d = CAM_MAX_STEP; if (d < -CAM_MAX_STEP) d = -CAM_MAX_STEP; cam_y += d;
    cam_moved = cam_x != ox || cam_y != oy;
    d = (int)vscroll + (cam_y - oy);           /* vscroll = cam_y mod 224, tracked */
    if (d < 0) d += 224; else if (d >= 224) d -= 224;
    vscroll = d;
    {
        unsigned char needR = (unsigned int)(cam_x + 255) >> 3;
        unsigned char needL = (unsigned int)(cam_x + 8) >> 3;
        unsigned char needB = (unsigned int)(cam_y + 191) >> 3;
        unsigned char needT = (unsigned int)cam_y >> 3;
        if (needR > (unsigned char)(col_lo + 31)) { col_lo++; col_pending = 1; pend_col = col_lo + 31; }
        else if (needL < col_lo) { col_lo--; col_pending = 1; pend_col = col_lo; }
        if (needB > (unsigned char)(row_lo + 27)) {
            row_lo++; if (++row_lo_slot == 28) row_lo_slot = 0;
            row_pending = 1; pend_row = row_lo + 27; pend_row_slot = row_lo_slot ? row_lo_slot - 1 : 27;
        } else if (needT < row_lo) {
            row_lo--; row_lo_slot = row_lo_slot ? row_lo_slot - 1 : 27;
            row_pending = 1; pend_row = row_lo; pend_row_slot = row_lo_slot;
        }
        if (col_pending) build_col(pend_col);
        if (row_pending) build_row(pend_row);
    }
}

/* ------------------------------------------------------------------ changed cells */
static void queue_redraw(unsigned char cx, unsigned char cy) {
    if (redraw_n < REDRAW_MAX) { redraw_x[redraw_n] = cx; redraw_y[redraw_n] = cy; redraw_n++; }
}
static void flush_redraws(void) {              /* up to three cells per VBlank */
    unsigned char i, k;
    for (i = 3; i && redraw_n; i--) {
        unsigned char tc, tr;
        redraw_n--;
        tc = redraw_x[redraw_n] << 1; tr = redraw_y[redraw_n] << 1;
        for (k = 0; k < 4; k++) {
            unsigned char c = tc + (k & 1), r = tr + (k >> 1);
            if (c < col_lo || c > (unsigned char)(col_lo + 31) || r < row_lo || r > (unsigned char)(row_lo + 27)) continue;
            SMS_setTileatXY(c & 31, r % 28, tile_entry(c, r));
        }
    }
}
void set_cleared(unsigned char cx, unsigned char cy) {
    unsigned int i = ((unsigned int)cy << 7) | cx;
    cleared[i >> 3] |= bitm[i & 7];
    queue_redraw(cx, cy);
}
void redraw_hidden(void) {                     /* portcullises and boss drops in this room */
    unsigned char cx, cy, x0 = (unsigned int)room_l >> 4, x1 = (unsigned int)(room_r - 1) >> 4;
    for (cy = (unsigned int)room_t >> 4; cy < (unsigned char)((unsigned int)room_b >> 4); cy++) {
        const unsigned char *p = &world_map[((unsigned int)cy << 7) | x0];
        for (cx = x0; ; cx++, p++) {
            if (*p == MT_GATE || (*p >= MT_FIRST_ITEM && item_drop[*p - MT_FIRST_ITEM])) queue_redraw(cx, cy);
            if (cx == x1) break;
        }
    }
}

/* shatter the whole vertical run of a breakable block type (P_BREAK*). A shutter
 * in a doorway is two cells thick, half in each room: both halves go at once. */
void break_column(unsigned char cx, unsigned char cy, unsigned char p) {
    while (cy > 0 && mt_prop[mt_at(cx, cy - 1)] == p) cy--;
    while (cy < WORLD_H && mt_prop[mt_at(cx, cy)] == p) {
        set_cleared(cx, cy);
        add_boom(cx << 4, cy << 4);
        if ((cx & 15) == 15) { if (mt_prop[mt_at(cx + 1, cy)] == p) set_cleared(cx + 1, cy); }
        else if ((cx & 15) == 0 && cx) { if (mt_prop[mt_at(cx - 1, cy)] == p) set_cleared(cx - 1, cy); }
        cy++;
    }
    sfx(SFX_BREAK);
}

/* ------------------------------------------------------------------ graphics
 * These are called from banked page code too, so they put back whatever bank
 * was mapped in slot 2 when they were called. */
static void load_runs(const unsigned char *blob, const unsigned int *r) {
    for (; r[1]; r += 3) SMS_loadTiles(blob + r[2], r[0], r[1] << 5);
}
void load_common_gfx(void) {
    unsigned char b = SMS_getROMBank();
    unsigned int i;
    for (i = 0; i < (NUM_MT - NZ_META) * 4; i++) meta_tiles[NZ_META * 4 + i] = common_meta[i];
    SMS_mapROMBank(GFX_BANK);
    load_runs(common_bg, common_runs);
    SMS_loadTiles(spr_tiles, 256, SPR_COMMON * 32);
    SMS_mapROMBank(b);
}
void load_zone(void) {
    unsigned char b = SMS_getROMBank(), i;
    unsigned int k;
    const ZoneHeader *z = (const ZoneHeader *)0x8000;       /* every zone bank starts with one */
    SMS_mapROMBank(ZONE_BANK0 + cur_zone);
    load_runs(z->bg, z->runs);
    SMS_loadTiles(z->spr, 256 + SPR_COMMON, (unsigned int)z->spr_n << 5);
    for (k = 0; k < NZ_META * 4; k++) meta_tiles[k] = z->meta[k];
    for (i = 0; i < NUM_FRAMES; i++) frame_tile[i] = z->frames[i];
    for (i = 0; i < 16; i++) zone_palette[i] = z->pal[i];
    SMS_mapROMBank(b);
}
void load_title_gfx(void) {                     /* overwrites tiles 96..447 */
    unsigned char b = SMS_getROMBank();
    SMS_mapROMBank(TITLE_BANK);
    SMS_loadTiles(title_bg, TITLE_TILE0, TITLE_TILES * 32);
    SMS_loadTileMap(0, 0, title_nt, 32 * 24 * 2);
    SMS_mapROMBank(b);
}

/* VBlank part: scroll registers, then the queued column/row/cells */
void stream_vblank(void) {
    SMS_setBGScrollX((unsigned char)(0 - cam_x));
    {
        unsigned char v = vscroll;
        if (shake) { v += (shake & 2) ? 2 : 0; if (v >= 224) v -= 224; }
        SMS_setBGScrollY(v);
    }
    if (col_pending) { write_col(pend_col); col_pending = 0; }
    if (row_pending) { write_row(pend_row_slot); row_pending = 0; }
    if (redraw_n) flush_redraws();
    vram_cam_x = cam_x; vram_cam_y = cam_y;
}

/* pause-map fog of war: the screen Wick is standing in */
void mark_explored(void) {
    unsigned char s = 0; int y = py + 8;
    while (y >= 192) { y -= 192; s += GRID_W; }
    s += (unsigned int)(px + 8) >> 8;
    explored[s >> 3] |= bitm[s & 7];
}
