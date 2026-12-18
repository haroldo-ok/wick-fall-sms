/* ===========================================================================
 * player.c - Wick: movement, Ember Form, gadgets, pickups and save lamps.
 *
 * Abilities are bits in `abilities` (AB_*, tools/content.py):
 *   AB_EMBER   tap DOWN twice to shrink to a coal; UP to stand up again
 *   AB_PUFF    second jump in mid-air     AB_HOOKS   cling to walls, kick off
 *   AB_DASH    double-tap dash            AB_COIL    hold 1 to charge a shot
 *   AB_SPRING  higher jumps               AB_OILSKIN water can't hurt
 *   AB_KEY     opens the Hearth door (world.c hides it)
 *
 * Position: (px, py) is the top-left of the 16x16 cell his LEGS are in, so the
 * feet are at py + 16 in both forms; pxf/pyf are 1/16 px. The hitbox is
 * x+3..x+12, from py + ptop down to py + 15: 23 px tall standing, 13 as an
 * ember, which is how one-cell crawlways work.
 * Movement is resolved a pixel at a time, so fast falls never tunnel.
 * ======================================================================== */
#include "game.h"

int px, py, pvx, pvy, save_x, save_y;
unsigned char pxf, pyf, facing, grounded, air_jumps, climbing, sliding, kick_t, drop_t, anim;
unsigned char dash_t, ember, charge_t, knocked;
signed char wall_dir, dash_dir, ptop;
unsigned char ph;
unsigned char tap_t, tap_dir, tap_dn;            /* double-tap detection */
unsigned char hp, hp_max, ammo, ammo_max, invuln, on_save, items_got;
unsigned char abilities;

void set_form(unsigned char as_ember) {
    ember = as_ember;
    ptop = as_ember ? TOP_EMBER : TOP_TALL;
    ph = 16 - ptop;
    charge_t = 0;
}

/* ------------------------------------------------------------------ collision */
static unsigned char blocked_x(int edge) {
    return solid_at(edge, py + 15) || solid_at(edge, py + 4) || (!ember && solid_at(edge, py + TOP_TALL));
}
static void move_x(void) {
    int t = (int)pxf + pvx;
    int d = t >> 4;
    pxf = t & 15;
    wall_dir = 0;
    while (d) {
        signed char s = d > 0 ? 1 : -1;
        int edge = s > 0 ? px + 13 : px + 2;
        if (blocked_x(edge)) {
            if (dash_t) {                             /* a dash shatters flint */
                signed char k;
                for (k = 15; k > -8; k -= 11)
                    if (prop_at(edge, py + k) == P_BREAKY)
                        break_column((unsigned int)edge >> 4, (unsigned int)(py + k) >> 4, P_BREAKY);
                if (!blocked_x(edge)) continue;
            }
            pxf = s > 0 ? 15 : 0; wall_dir = s; pvx = 0; dash_t = 0; return;
        }
        px += s; d -= s;
    }
}
/* one-way ledges and ladder tops: solid only from above, at a cell's top edge */
static unsigned char oneway_at(int x, int feet) {
    unsigned char p;
    if (feet & 15) return 0;
    p = prop_at(x, feet);
    if (p == P_ONEWAY) return 1;
    if (p == P_LADDER && prop_at(x, feet - 16) != P_LADDER) return 1;
    return 0;
}
static unsigned char feet_support(int feet) {
    if (solid_at(px + 3, feet) || solid_at(px + 12, feet)) return 1;
    if (climbing || drop_t) return 0;
    return oneway_at(px + 3, feet) || oneway_at(px + 12, feet);
}
static unsigned char head_hits(int y) { return solid_at(px + 3, y) || solid_at(px + 12, y); }
static void move_y(void) {
    int t = (int)pyf + pvy;
    int d = t >> 4;
    pyf = t & 15;
    while (d) {
        if (d > 0) {
            if (feet_support(py + 16)) { pyf = 0; pvy = 0; return; }
            py++; d--;
        } else {
            if (head_hits(py + ptop - 1)) { pyf = 0; pvy = 0; return; }
            py--; d++;
        }
    }
}

/* ------------------------------------------------------------------ damage */
void kill_player(void) {
    hp = 0;
    game_state = ST_DEAD; state_timer = DEATH_FRAMES; music_on = 0;
    add_boom(px, py); add_boom(px - 8, py - 12); add_boom(px + 8, py - 8); sfx(SFX_BOOM);
}
void hurt_player(int from_x, unsigned char dmg) {
    if (invuln || game_state != ST_PLAY) return;
    invuln = HURT_INVULN; climbing = 0; sliding = 0; dash_t = 0; charge_t = 0;
    pvy = -KNOCK_VY;
    pvx = (px + 8 < from_x) ? -KNOCK_VX : KNOCK_VX;
    kick_t = KNOCK_LOCK; knocked = KNOCK_LOCK + 4;
    flash_t = FLASH_HURT_T; flash_col = FLASH_HURT_COL;
    sfx(SFX_HURT);
    if (hp > dmg) hp -= dmg; else kill_player();
}

/* ------------------------------------------------------------------ items */
static void collect(unsigned char cx, unsigned char cy, unsigned char m) {
    unsigned char k = m - MT_FIRST_ITEM, arg = item_arg[k];
    set_cleared(cx, cy);
    sfx(SFX_PICKUP);
    item_screen_pending = m;                          /* the main loop shows the page */
    switch (item_effect[k]) {
    case FX_WEAPON:
        weapons_owned |= bitm[arg];
        if (weapon_defs[arg].pattern != PAT_BOMB) cur_weapon = arg;
        if (weapon_defs[arg].ammo) ammo_max += START_AMMO;
        break;
    case FX_ABILITY: abilities |= arg; break;
    case FX_TANK:    hp_max += arg; break;
    case FX_AMMO:    ammo_max += arg; break;
    case FX_WIN:     hp = hp_max; start_escape(); return;
    }
    items_got++;
    hp = hp_max; ammo = ammo_max;
}

/* ------------------------------------------------------------------ per frame */
static void update_ladder(int cx, unsigned char dn) {
    pvy = (keys & PORT_A_KEY_UP) ? -CLIMB : dn ? CLIMB : 0;
    if (keys & PORT_A_KEY_LEFT) facing = 1;
    if (keys & PORT_A_KEY_RIGHT) facing = 0;
    move_y();
    if (pvy < 0 && prop_at(cx, py + 15) != P_LADDER) {          /* climbed out the top */
        climbing = 0; py = ((((py + 15) >> 4) + 1) << 4) - 16; pyf = 0;
    } else if (prop_at(cx, py + 8) != P_LADDER && prop_at(cx, py + 15) != P_LADDER) climbing = 0;
    else if (pvy > 0 && solid_at(cx, py + 16)) climbing = 0;     /* reached the floor */
    if (pressed & PORT_A_KEY_2) { climbing = 0; if (!dn) { pvy = -LADDER_JUMP_V; sfx(SFX_JUMP); } }
    if (pvy) anim++;
}

/* Flint Dash: tap a direction twice quickly while on the ground */
static void check_dash(void) {
    unsigned char d = (pressed & PORT_A_KEY_LEFT) ? 1 : (pressed & PORT_A_KEY_RIGHT) ? 2 : 0;
    if (tap_t) tap_t--;
    if (!d) return;
    if (HAS(AB_DASH) && !ember && grounded && tap_t && tap_dir == d) {
        dash_t = DASH_T; dash_dir = d == 1 ? -1 : 1; tap_t = 0; sfx(SFX_ZAP);
    } else { tap_t = DASH_TAP_WINDOW; tap_dir = d; }
}
/* Ember Form: DOWN twice to shrink; UP to stand, if there is headroom */
static void check_form(void) {
    if (tap_dn) tap_dn--;
    if (!ember) {
        if (pressed & PORT_A_KEY_DOWN) {
            if (tap_dn && HAS(AB_EMBER)) { set_form(1); sliding = 0; dash_t = 0; add_boom(px, py); sfx(SFX_ZAP); tap_dn = 0; }
            else tap_dn = EMBER_TAP_WINDOW;
        }
    } else if ((pressed & PORT_A_KEY_UP) && !head_hits(py + TOP_TALL) && !head_hits(py + 2)) {
        set_form(0); sfx(SFX_JUMP);
    }
}

static unsigned char jump_v;
static void update_platforming(unsigned char dn) {
    jump_v = ember ? EMBER_HOP_V : HAS(AB_SPRING) ? JUMP_V_HI : JUMP_V;
    check_dash();
    if (dash_t) {
        dash_t--; pvx = dash_dir * DASH_V; facing = dash_dir < 0;
        if (!grounded) dash_t = 0;                    /* dashes stay on the ground */
        if ((dash_t & 3) == 0) add_boom(px - dash_dir * 6, py + 2);
    }
    else if (kick_t) kick_t--;
    else if (keys & PORT_A_KEY_LEFT)  { pvx = -WALK; facing = 1; }
    else if (keys & PORT_A_KEY_RIGHT) { pvx = WALK; facing = 0; }
    else pvx = 0;
    if (knocked) knocked--;
    move_x();

    /* ---- wall cling (Soot Hooks): 1 = wall on the left, 2 = on the right */
    sliding = 0;
    if (HAS(AB_HOOKS) && !ember && !grounded && pvy > 0) {
        if ((keys & PORT_A_KEY_LEFT) && blocked_x(px + 2)) sliding = 1;
        else if ((keys & PORT_A_KEY_RIGHT) && blocked_x(px + 13)) sliding = 2;
        if (sliding && pvy > SLIDE_V) pvy = SLIDE_V;
    }

    /* ---- jumping: drop through a ledge, jump, wall kick, Puff Valve */
    if (pressed & PORT_A_KEY_2) {
        if (grounded && dn && !boss_lock && (oneway_at(px + 3, py + 16) || oneway_at(px + 12, py + 16)) &&
            !solid_at(px + 3, py + 16) && !solid_at(px + 12, py + 16)) {
            drop_t = DROP_THROUGH_T; py++; grounded = 0;
        } else if (grounded) { pvy = -jump_v; dash_t = 0; grounded = 0; sfx(SFX_JUMP); }
        else if (sliding) {
            pvy = -jump_v; pvx = sliding == 1 ? WALLJUMP_VX : -WALLJUMP_VX; facing = sliding == 1 ? 0 : 1;
            kick_t = WALLJUMP_LOCK; air_jumps = 1; sliding = 0; sfx(SFX_JUMP);
            add_boom(px + (facing ? 8 : -8), py);
        } else if (HAS(AB_PUFF) && !ember && air_jumps) {
            pvy = -jump_v; air_jumps = 0; sfx(SFX_JUMP); add_boom(px, py + 10);
        }
    }
    if (!(keys & PORT_A_KEY_2) && pvy < -SHORT_HOP_V && !kick_t && pvy > -DRAFT_V + 24) pvy = -SHORT_HOP_V;   /* variable jump */
    if (!grounded) { pvy += GRAV; if (pvy > MAXFALL) pvy = MAXFALL; }
    if (ember && prop_at(px + 8, py + 8) == P_VENT) pvy = -DRAFT_V;      /* drafts lift an ember */
    move_y();
    if (pvx) anim++; else anim = 0;
}

/* glass, water, items and lamps under Wick */
static void touch_cells(void) {
    int cx = px + 8;
    unsigned char p = prop_at(px + 4, py + 14);
    if (p != P_SPIKE && p != P_WATER && p != P_DEEP) p = prop_at(px + 11, py + 14);
    if ((p == P_WATER || p == P_DEEP) && HAS(AB_OILSKIN)) p = P_EMPTY;
    if (p == P_DEEP) { if (game_state == ST_PLAY) kill_player(); return; }
    if ((p == P_SPIKE || p == P_WATER) && !invuln) {
        hurt_player(cx + (facing ? -16 : 16), p == P_WATER ? WATER_DMG : SPIKE_DMG);
        if (game_state == ST_PLAY) pvy = -HAZARD_BOUNCE;
    }
    {                                                 /* an item at his legs or his head? */
        int iy = py + 8;
        p = prop_at(cx, iy);
        if (p != P_ITEM && !ember && prop_at(cx, py - 4) == P_ITEM) { p = P_ITEM; iy = py - 4; }
        if (p == P_ITEM) {
            unsigned char tx = (unsigned int)cx >> 4, ty = (unsigned int)iy >> 4;
            collect(tx, ty, mt_at(tx, ty));
            return;
        }
    }
    if (p == P_SAVE) {
        if (!on_save) {
            on_save = 1; hp = hp_max; ammo = ammo_max;
            if (!escape_on) { save_x = px & ~15; save_y = py & ~15; save_game(); }
            flash_t = FLASH_SAVE_T; flash_col = FLASH_SAVE_COL; sfx(SFX_SAVE);
        }
    } else on_save = 0;
    if (p == P_EXIT && escape_on) { game_state = ST_WIN; state_timer = 0; music_on = 0; }
}

void update_player(void) {
    int cx;
    unsigned char dn = (keys & PORT_A_KEY_DOWN) != 0;
    if (invuln) invuln--;
    if (drop_t) drop_t--;
    cx = px + 8;

    /* grab a ladder: UP inside one, DOWN on top of one, DOWN inside a tall one */
    if (!climbing) {
        unsigned char up = (keys & PORT_A_KEY_UP) != 0;
        if ((up || dn) && !ember && !kick_t) {
            if (up && prop_at(cx, py + 8) == P_LADDER) climbing = 1;
            else if (dn && grounded && prop_at(cx, py + 16) == P_LADDER) { climbing = 1; py++; }
            else if (dn && !grounded && prop_at(cx, py + 8) == P_LADDER) climbing = 1;
            if (climbing) { px = (cx & ~15); pxf = 0; pvx = 0; pvy = 0; sliding = 0; dash_t = 0; }
        }
        if (!climbing) check_form();
    }
    if (climbing) update_ladder(cx, dn);
    else update_platforming(dn);

    grounded = !climbing && pvy >= 0 && feet_support(py + 16);
    if (grounded) { pvy = 0; pyf = 0; air_jumps = 1; }

    /* ---- button 1 */
    {
        unsigned char aim = climbing || !(keys & PORT_A_KEY_UP) ? AIM_FWD
                          : (keys & (PORT_A_KEY_LEFT | PORT_A_KEY_RIGHT)) ? AIM_DIAG : AIM_UP;
        if (pressed & PORT_A_KEY_1) {
            if (ember) drop_cinder();
            else if (dn && !climbing) next_weapon();
            else fire_weapon(aim, 0);
        }
        if (HAS(AB_COIL) && !ember) {                 /* Kindle Coil */
            if (keys & PORT_A_KEY_1) { if (charge_t < CHARGE_T) charge_t++; }
            else { if (charge_t == CHARGE_T) fire_weapon(aim, 1); charge_t = 0; }
        }
    }
    touch_cells();
    if (px < 0) px = 0;
    if (px > WORLD_PW - 16) px = WORLD_PW - 16;
    if ((frame_ct & 15) == 0) mark_explored();
}

/* fresh game */
void player_reset(void) {
    px = START_X * 16; py = START_Y * 16; pxf = pyf = 0;
    pvx = pvy = 0; facing = 0; grounded = 0; air_jumps = 1; climbing = 0; sliding = 0; kick_t = 0; drop_t = 0; knocked = 0;
    hp = hp_max = START_HP; ammo = ammo_max = 0; invuln = 0;
    abilities = 0; weapons_owned = START_WEAPONS; cur_weapon = 0; fire_cool = 0;
    dash_t = 0; tap_t = 0; tap_dn = 0; set_form(0);
    items_got = 0;
    save_x = px; save_y = py; on_save = 0;
}
