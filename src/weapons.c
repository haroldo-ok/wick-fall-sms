/* ===========================================================================
 * weapons.c - Wick's weapons, run from weapon_defs (tools/content.py).
 *
 *   PAT_STRAIGHT  one shot                PAT_SPREAD   three shots in a fan
 *   PAT_MISSILE   one shot that speeds up PAT_WAVE     a shot that snakes
 *   PAT_BOMB      a cinder: sits, then bursts (Ember Form only)
 * Aim is forward, up, or diagonal. A charged shot (Kindle Coil) is the current
 * weapon's shot, bigger and CHARGE_MULT times as strong.
 * ======================================================================== */
#include "game.h"

Bullet pb[MAX_PB];
unsigned char weapons_owned, cur_weapon, fire_cool;

static unsigned char count_shots(unsigned char w) {
    unsigned char i, n = 0;
    for (i = 0; i < MAX_PB; i++) if (pb[i].life && pb[i].w == w) n++;
    return n;
}
static unsigned char shot_big;
static void add_shot(unsigned char w, int x, int y, signed char vx, signed char vy) {
    unsigned char i;
    Bullet *b = pb;
    for (i = MAX_PB; i; i--, b++) if (!b->life) {
        b->life = weapon_defs[w].life; b->w = w; b->t = 0; pb_live++;
        b->x = x; b->y = y; b->ox = vy ? x : y;      /* wave: the line it swings around */
        b->vx = vx; b->vy = vy; b->big = shot_big;
        b->dmg = weapon_defs[w].dmg; if (shot_big) b->dmg *= CHARGE_MULT;
        return;
    }
}

void fire_weapon(unsigned char aim, unsigned char charged) {
    const WeaponDef *d = &weapon_defs[cur_weapon];
    signed char s, sp, vx, vy;
    int x, y;
    if (charged) { if (d->ammo) return; }
    else {
        if (!(weapons_owned & bitm[cur_weapon]) || fire_cool) return;
        if (count_shots(cur_weapon) + (d->pattern == PAT_SPREAD ? 2 : 0) >= d->max) return;
        if (d->ammo) { if (!ammo) { sfx(SFX_HIT); return; } ammo--; }
    }
    shot_big = charged;
    fire_cool = d->cooldown;
    sp = d->pattern == PAT_MISSILE ? MISSILE_START : d->speed;
    s = facing ? -1 : 1;
    if (sliding) s = sliding == 1 ? 1 : -1;           /* clinging: fire away from the wall */
    if (aim == AIM_UP)        { x = px + (facing ? 1 : 7); y = py - 22; vx = 0; vy = -sp; }
    else if (aim == AIM_DIAG) { x = px + (s < 0 ? -4 : 12); y = py - 16; vx = s * (sp - (sp >> 2)); vy = -(sp - (sp >> 2)); }
    else                      { x = px + (s < 0 ? -4 : 12); y = py - 7; vx = s * sp; vy = 0; }
    add_shot(cur_weapon, x, y, vx, vy);
    if (d->pattern == PAT_SPREAD) {                   /* the two outer shots of the fan */
        if (aim == AIM_UP)        { add_shot(cur_weapon, x, y, -1, vy); add_shot(cur_weapon, x, y, 1, vy); }
        else if (aim == AIM_DIAG) { add_shot(cur_weapon, x, y, vx, vy + 2); add_shot(cur_weapon, x, y, vx - s * 2, vy); }
        else                      { add_shot(cur_weapon, x, y, vx, -1); add_shot(cur_weapon, x, y, vx, 1); }
    }
    sfx(charged ? SFX_ZAP : d->sfx);
}

void drop_cinder(void) {
    if (!(weapons_owned & bitm[W_CINDER]) || fire_cool || count_shots(W_CINDER) >= weapon_defs[W_CINDER].max) return;
    shot_big = 0;
    add_shot(W_CINDER, px + 4, py, 0, 0);
    fire_cool = weapon_defs[W_CINDER].cooldown;
    sfx(SFX_HIT);
}

void next_weapon(void) {                              /* DOWN + 1 */
    unsigned char i, w = cur_weapon;
    for (i = 0; i < NUM_WEAPONS; i++) {
        w = (w + 1 == NUM_WEAPONS) ? 0 : w + 1;
        if ((weapons_owned & bitm[w]) && weapon_defs[w].pattern != PAT_BOMB) break;
    }
    if (w != cur_weapon) { cur_weapon = w; sfx(SFX_PICKUP); }
}

static unsigned char breaks(unsigned char p) {         /* block property -> BRK_* bit */
    return p >= P_BREAKB && p <= P_BREAKC ? bitm[p - P_BREAKB] : 0;
}
static void burst(Bullet *b) {                        /* a cinder goes off */
    signed char dx, dy;
    unsigned char j, p;
    int cx = b->x + 4, cy = b->y + 10;
    Enemy *e = en;
    for (dy = -16; dy <= 16; dy += 16)
        for (dx = -16; dx <= 16; dx += 16) {
            p = prop_at(cx + dx, cy + dy);
            if (breaks(p) & weapon_defs[W_CINDER].breaks) break_column((unsigned int)(cx + dx) >> 4, (unsigned int)(cy + dy) >> 4, p);
        }
    add_boom(cx - 8, cy - 12); add_boom(cx - 18, cy - 8); add_boom(cx + 2, cy - 8);
    sfx(SFX_BREAK);
    for (j = MAX_EN; j; j--, e++) {
        unsigned char sz;
        if (!e->type || e->flash) continue;
        sz = e->d->size;
        if ((unsigned int)(cx - e->x + CINDER_RADIUS) < (unsigned char)(sz + 2 * CINDER_RADIUS) &&
            (unsigned int)(cy - e->y + CINDER_RADIUS) < (unsigned char)(sz + 2 * CINDER_RADIUS))
            damage_enemy(e, b->dmg, W_CINDER);
    }
}

static void move_shot(Bullet *b, const WeaponDef *d) {
    b->t++;
    switch (d->pattern) {
    case PAT_MISSILE:                                 /* accelerate to full speed */
        if ((b->t & 3) == 0) {
            signed char m = d->speed;
            if (b->vx > 0 && b->vx < m) b->vx++;
            if (b->vx < 0 && b->vx > -m) b->vx--;
            if (b->vy < 0 && b->vy > -m) b->vy--;
        }
        break;
    case PAT_WAVE:                                    /* swing across its line of travel */
        if (b->vx && b->vy) break;
        if (b->vy) { b->y += b->vy; b->x = b->ox + (sin64[(b->t << 2) & 63] >> WAVE_AMP); }
        else       { b->x += b->vx; b->y = b->ox + (sin64[(b->t << 2) & 63] >> WAVE_AMP); }
        return;
    case PAT_BOMB: return;
    }
    b->x += b->vx; b->y += b->vy;
}

void update_bullets(void) {
    unsigned char i, j;
    Bullet *b = pb;
    if (fire_cool) fire_cool--;
    if (pb_live) {
    pb_live = 0;
    for (i = MAX_PB; i; i--, b++) {
        const WeaponDef *d;
        int hx, hy;
        unsigned char p;
        if (!b->life) continue;
        d = &weapon_defs[b->w];
        b->life--;
        if (d->pattern == PAT_BOMB) { if (b->life) pb_live++; else burst(b); continue; }
        move_shot(b, d);
        hx = b->x + 4; hy = b->y + 8;
        if (hx < cam_x || hx > cam_x + 256 || hy < cam_y - 8 || hy > cam_y + 200) { b->life = 0; continue; }
        if (!d->walls) {
            p = prop_at(hx, hy);
            if (IS_SOLID(p)) {
                if (breaks(p) & d->breaks) break_column((unsigned int)hx >> 4, (unsigned int)hy >> 4, p);
                else add_boom(hx - 8, hy - 8);
                b->life = 0;
                continue;
            }
        }
        {
            Enemy *e = en;
            unsigned char m = b->big ? 6 : 1;         /* charged shots are fatter */
            for (j = MAX_EN; j; j--, e++) {
                unsigned char sz;
                if (!e->type || e->flash) continue;
                sz = e->d->size + m + m;
                if ((unsigned int)(hx - e->x + m) < sz && (unsigned int)(hy - e->y + m) < sz) {
                    if (!d->pierce && !b->big) b->life = 0;
                    damage_enemy(e, b->dmg, b->w);
                    if (d->pattern == PAT_MISSILE) add_boom(e->x, e->y);
                    if (!b->life) break;
                }
            }
        }
        if (b->life) pb_live++;
    }
    }
    if (ex_live) {
        Boom *x = ex;
        ex_live = 0;
        for (i = MAX_EX; i; i--, x++) if (x->t) { if (--x->t) ex_live++; }
    }
}
