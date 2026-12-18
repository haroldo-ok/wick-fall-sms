/* ===========================================================================
 * render.c - builds the sprite list each frame; streams Wick's current frame.
 *
 * Sprites are 8x16 ("tall" mode); a 16x16 actor is two sprites, Wick is four
 * (two as an ember), a boss is eight. The VDP shows at most 8 sprites on one
 * scanline, so the HUD goes first to always win that budget. Sprites are
 * shifted 8 px left by the VDP (so they can slide in at the left edge).
 *
 * Wick's art is not kept in VRAM: hero_vblank() copies the 8 tiles of the
 * frame being shown (256 bytes) from bank HERO_BANK when it changes.
 * ======================================================================== */
#include "game.h"

/* SMSlib says SMS_addSprite preserves DE, yet it takes an argument in DE, and
 * SDCC 4.2 then reuses DE as if it still held the old value. These thin
 * wrappers make no such promise, so callers reload what they need. (y is 16 bits wide, as in SMSlib.h: that decides
 * which registers the arguments travel in.) */
static void put1_f(unsigned int y, unsigned int x_tile) __naked __sdcccall(1) { (void)y; (void)x_tile; __asm__("jp _SMS_addSprite_f"); }
static void put4_f(unsigned int y, unsigned int x_tile) __naked __sdcccall(1) { (void)y; (void)x_tile; __asm__("jp _SMS_addFourAdjoiningSprites_f"); }
#define PUT1(x, y, t) put1_f((unsigned char)(y), ((unsigned int)(unsigned char)(x) << 8) | (unsigned char)(t))
#define PUT4(x, y, t) put4_f((unsigned char)(y), ((unsigned int)(unsigned char)(x) << 8) | (unsigned char)(t))

static int org_x, org_y;                 /* cam - sprite offsets, set once per frame */
static void spr(int x, int y, unsigned char tile) {
    unsigned int sx = x - org_x, sy = y - org_y;             /* on screen: sx 0..255, sy 0..206 */
    if (sx > 255 || sy > 206) return;
    PUT1((unsigned char)sx, (unsigned char)(sy - 16), tile);
}
static void spr16(int x, int y, unsigned char t) {
    unsigned int sx = x - org_x, sy = y - org_y;
    if (sy > 206) return;
    if (sx <= 255) PUT1((unsigned char)sx, (unsigned char)(sy - 16), t);
    sx += 8;
    if (sx <= 255) PUT1((unsigned char)sx, (unsigned char)(sy - 16), t + 2);
}
static void spr32(int x, int y, unsigned char t) {
    unsigned int sx = x - org_x, sy = y - org_y, sy2 = sy + 16;
    if (sx <= 255 - 24) {                     /* fully on screen across: 4 sprites per row in one call */
        if (sy <= 206) PUT4((unsigned char)sx, (unsigned char)(sy - 16), t);
        if (sy2 <= 206) PUT4((unsigned char)sx, (unsigned char)(sy2 - 16), t + 8);
        return;
    }
    {
        unsigned char c;
        for (c = 4; c; c--, sx += 8, t += 2) {
            if (sx > 255) continue;
            if (sy <= 206) PUT1((unsigned char)sx, (unsigned char)(sy - 16), t);
            if (sy2 <= 206) PUT1((unsigned char)sx, (unsigned char)(sy2 - 16), t + 8);
        }
    }
}
static void hud_num(unsigned char x, unsigned char y, unsigned char v) {          /* two digits */
    unsigned char tens = 0;
    while (v >= 10) { v -= 10; tens += 2; }
    PUT1(x, y, S_DIGIT0 + tens);
    PUT1(x + 8, y, S_DIGIT0 + (v << 1));
}

static void hud_weapon(unsigned char tile, unsigned char uses_ammo) {
    if (uses_ammo) hud_num(60, 7, ammo);
    PUT1(50, 7, tile);
}

/* ------------------------------------------------------------------ Wick */
unsigned char hero_frame, hero_shown;
static unsigned char pick_frame(void) {
    unsigned char f, left = facing;
    if (ember) f = HF_EMBER0 + ((frame_ct >> 3) & 1);
    else if (climbing) { f = HF_CLIMB0; left = (anim >> 3) & 1; }
    else if (knocked) f = HF_HURT;
    else if (sliding) { f = HF_SLIDE; left = sliding == 1; }
    else {
        unsigned char aim = !(keys & PORT_A_KEY_UP) ? 0 : (keys & (PORT_A_KEY_LEFT | PORT_A_KEY_RIGHT)) ? 2 : 1;
        if (!grounded) f = aim == 1 ? HF_UPAIR : aim ? HF_DIAGAIR : pvy < 0 ? HF_JUMP : HF_FALL;
        else if (aim) f = aim == 1 ? HF_UP : HF_DIAG;
        else if (pvx) f = HF_RUN0 + ((anim >> (dash_t ? 1 : 2)) & 3);
        else f = HF_STAND;
    }
    return left ? f + HERO_N : f;
}
void hero_vblank(unsigned char force) {
    if (force || hero_frame != hero_shown) {
        const unsigned char *p = hero_tiles + ((unsigned int)hero_frame << 8);
        hero_shown = hero_frame;
        SMS_mapROMBank(HERO_BANK);
        if (force) SMS_loadTiles(p, 256 + S_HERO, 256);
        else { UNSAFE_SMS_VRAMmemcpy128((256 + S_HERO) * 32, p); UNSAFE_SMS_VRAMmemcpy128((256 + S_HERO + 4) * 32, p + 128); }
        SMS_mapROMBank(MAP_BANK);
    }
}

/* each pool gets its own small function: SDCC keeps the walking pointer in
 * registers that way (one big function spills everything to the stack) */
static void draw_bullets(void) {
    Bullet *b = pb;
    unsigned char i;
    for (i = MAX_PB; i; i--, b++) if (b->life) {
        const WeaponDef *w = &weapon_defs[b->w];
        if (b->big) { spr16(b->x - 4, b->y, S_CHARGED); continue; }
        if (b->w == W_CINDER && b->life < 18 && (b->life & 2)) continue;
        spr(b->x, b->y, b->vy && b->vx ? (b->vx > 0 ? w->spr_ur : w->spr_ul) : b->vy ? w->spr_u : b->vx < 0 ? w->spr_l : w->spr_r);
    }
}
static void draw_shots(void) {
    Shot *s = es;
    unsigned char i;
    for (i = MAX_ES; i; i--, s++) if (s->life) spr(s->x, s->y, S_ENSHOT);
}
static void draw_orbs(void) {
    Orb *o = orb;
    unsigned char i;
    for (i = MAX_ORB; i; i--, o++)
        if (o->life && (o->life > ORB_BLINK || (o->life & 4))) spr(o->x, o->y, o->ammo ? S_DROP_S : S_DROP_E);
}
static void draw_enemies(void) {
    Enemy *e = en;
    unsigned char i;
    for (i = MAX_EN; i; i--, e++) {           /* (update_enemies picked each frame) */
        unsigned char t = e->tile;
        if (!t || !e->type) continue;
        if (e->d->size == 32) spr32(e->x, e->y, t);
        else spr16(e->x, e->y, t);
    }
}
static void draw_booms(void) {
    Boom *x = ex;
    unsigned char i;
    for (i = MAX_EX; i; i--, x++) if (x->t & 1) spr16(x->x, x->y, x->t > 8 ? S_PUFF0 : S_PUFF1);
}

void draw_sprites(void) {
    org_x = cam_x - 8; org_y = cam_y - 15;
    SMS_initSprites();
    PUT1(16, 7, S_EICON);
    hud_num(25, 7, hp);
    hud_weapon(weapon_defs[cur_weapon].spr_r, weapon_defs[cur_weapon].ammo);
    if (boss_slot != 0xFF && !boss_upload && boss_hp) {
        unsigned char v = boss_hp, h = 0;
        while (v >= 100) { v -= 100; h++; }
        PUT1(212, 7, S_ENSHOT); if (h) PUT1(221, 7, S_DIGIT0 + (h << 1));
        hud_num(229, 7, v);
    }
    if (escape_on) {
        unsigned char m = 0, s = esc_sec;
        while (s >= 60) { s -= 60; m += 2; }
        PUT1(212, 7, S_DIGIT0 + m); PUT1(219, 7, S_COLON); hud_num(226, 7, s);
    }
    hero_frame = pick_frame();
    if (game_state != ST_DEAD && (!invuln || (invuln & 2))) {
        if (charge_t == CHARGE_T && (frame_ct & 2)) spr(px + (facing ? -4 : 12), py - 7, S_DROP_E);
        if (!ember) spr16(px, py - 16, S_HERO);
        spr16(px, py, S_HERO + 4);
    }
    if (pb_live) draw_bullets();
    if (es_live) draw_shots();
    if (orb_live) draw_orbs();
    draw_enemies();
    if (ex_live) draw_booms();
    SMS_finalizeSprites();
}
