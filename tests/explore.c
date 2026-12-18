/* explore.c - can the game really be finished?
 *
 * Compiles the game's own player.c and world.c natively and searches the whole
 * world with real controller input: every state is the true player state, every
 * step is STEP frames of real physics. It plays the progression in order; a
 * gadget is only granted once Wick has physically reached it, and shutters only
 * open for gadgets he owns. Anything that hurts is treated as impassable.
 *
 * For each stage it also checks the way back: from where the gadget was, the
 * surface must still be reachable.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "game.h"            /* a 16-bit-int copy made by tests/run.py */

/* --- what main.c and friends normally provide */
unsigned char game_state, frame_ct, state_timer, play_sub, flash_t, flash_col, shake, item_screen_pending, escape_on, esc_sec, esc_sub;
uint16_t play_seconds, keys, pressed, prev_keys;
const unsigned char bitm[8] = { 1, 2, 4, 8, 16, 32, 64, 128 };
volatile unsigned char music_on, music_track, music_restart, sfx_req;
unsigned char boss_dead, boss_slot = 0xFF, fire_cool, weapons_owned, cur_weapon;
void sfx(unsigned char i) { (void)i; } void zone_music(void) {} void add_boom(int16_t x, int16_t y) { (void)x; (void)y; }
void fire_weapon(unsigned char a, unsigned char c) { (void)a; (void)c; } void drop_cinder(void) {} void next_weapon(void) {} void save_game(void) {}
void start_escape(void) { escape_on = 1; }

/* --- saved player state */
typedef struct { int16_t px, py, pvx, pvy; unsigned char pxf, pyf, facing, grounded, air_jumps, climbing, sliding, kick_t, drop_t, dash_t, ember, knocked, tap_dn; uint16_t prev; } St;
extern unsigned char tap_dn;
typedef struct { St s; int32_t parent; unsigned char in; unsigned short cost; } Node;
static Node *nodes; static int32_t nn, cap;
static int32_t *hash; static uint32_t hmask;
static void get(St *s) { memset(s, 0, sizeof *s); s->px = px; s->py = py; s->pvx = pvx; s->pvy = pvy; s->pxf = pxf; s->pyf = pyf; s->facing = facing; s->grounded = grounded;
    s->air_jumps = air_jumps; s->climbing = climbing; s->sliding = sliding; s->kick_t = kick_t; s->drop_t = drop_t; s->dash_t = dash_t; s->ember = ember; s->knocked = knocked; s->tap_dn = tap_dn; s->prev = prev_keys; }
static void put(const St *s) { px = s->px; py = s->py; pvx = s->pvx; pvy = s->pvy; pxf = s->pxf; pyf = s->pyf; facing = s->facing; grounded = s->grounded;
    air_jumps = s->air_jumps; climbing = s->climbing; sliding = s->sliding; kick_t = s->kick_t; drop_t = s->drop_t; dash_t = 0; knocked = s->knocked; tap_dn = s->tap_dn; set_form(s->ember); prev_keys = s->prev; }
static uint64_t key_of(const St *s) {          /* states this alike are not searched twice */
    uint64_t k = s->px >> 2; k = k << 11 | s->py >> 2; k = k << 5 | ((s->pvy + 128) >> 4 & 31); k = k << 1 | s->air_jumps; k = k << 1 | s->ember; k = k << 1 | s->climbing;
    k = k << 1 | (s->kick_t != 0); k = k << 1 | s->grounded; k = k << 1 | ((s->prev & PORT_A_KEY_2) != 0); return k; }
static int32_t add(const St *s, int32_t parent, unsigned char in) {
    uint64_t k = key_of(s); uint32_t h = (uint32_t)((k * 0x9E3779B97F4A7C15ull) >> 40) & hmask;
    while (hash[h] >= 0) { if (key_of(&nodes[hash[h]].s) == k) return -1; h = (h + 1) & hmask; }
    if (nn == cap) { fprintf(stderr, "node limit\n"); return -1; }
    hash[h] = nn; nodes[nn].s = *s; nodes[nn].parent = parent; nodes[nn].in = in; return nn++;
}
enum { STEP = 5 };
static const unsigned char INPUTS[] = { 0, PORT_A_KEY_LEFT, PORT_A_KEY_RIGHT, PORT_A_KEY_2, PORT_A_KEY_LEFT | PORT_A_KEY_2, PORT_A_KEY_RIGHT | PORT_A_KEY_2,
    PORT_A_KEY_UP, PORT_A_KEY_DOWN, PORT_A_KEY_DOWN | PORT_A_KEY_2 };
#define SHRINK 0x80                             /* macro: tap DOWN twice */

static int bad;                                 /* hurt, died or left the rules this step */
static void frame(uint16_t k) {
    unsigned char r;
    keys = k; pressed = keys & ~prev_keys; prev_keys = keys; frame_ct = 1; invuln = 0; hp = 90;
    update_player();
    if (game_state == ST_WIN) game_state = ST_PLAY;        /* touched the street lamp: that is the goal */
    if (game_state != ST_PLAY || hp < 90) { bad = 1; game_state = ST_PLAY; }
    item_screen_pending = 0;
    r = room_at(px + 8, py + 8);
    if (r != cur_room) {                        /* change_room() in main.c */
        int cx = px + 8, cy = py + 8;
        if (cx >= room_r) px = room_r + 8; else if (cx < room_l) px = room_l - 24;
        else if (cy >= room_b) py = room_b; else if (cy < room_t) { py = room_t - 20; if (!climbing && pvy > -64) pvy = -64; }
        pxf = pyf = 0; set_room(r);
    }
}
static void apply(unsigned char in) {
    int i; bad = 0;
    if (in == SHRINK) { frame(0); frame(PORT_A_KEY_DOWN); frame(0); frame(PORT_A_KEY_DOWN); frame(0); return; }
    for (i = 0; i < STEP && !bad; i++) frame(in);
}
static unsigned char seen_cell[WORLD_H][WORLD_W];
/* search from state `from`; stop when Wick's cell is (tx, ty). Returns the node or -1 */
static int32_t search(const St *from, int tx, int ty) {
    int32_t i; unsigned k;
    memset(hash, 0xFF, (hmask + 1) * sizeof *hash); memset(seen_cell, 0, sizeof seen_cell); nn = 0;
    add(from, -1, 0);
    for (i = 0; i < nn; i++) {
        const St *s = &nodes[i].s; int cx = (s->px + 8) >> 4, cy = (s->py + 8) >> 4;
        if (cy >= 0 && cy < WORLD_H) seen_cell[cy][cx] = 1;
        if (cx == tx && (cy == ty || (!s->ember && cy == ty + 1 && ((s->py - 4) >> 4) == ty))) return i;
        for (k = 0; k <= sizeof INPUTS; k++) {
            unsigned char in = k < sizeof INPUTS ? INPUTS[k] : SHRINK; St n;
            if (in == SHRINK && (!HAS(AB_EMBER) || nodes[i].s.ember || !nodes[i].s.grounded)) continue;
            put(&nodes[i].s); set_room(room_at(px + 8, py + 8));
            apply(in);
            if (bad) continue;
            get(&n); add(&n, i, in);
        }
    }
    return -1;
}
static void open_blocks(void) {                 /* shutters his gadgets can open */
    int x, y;
    for (y = 0; y < WORLD_H; y++) for (x = 0; x < WORLD_W; x++) {
        unsigned char m = world_map[y * WORLD_W + x], p = mt_prop[m], w, b;
        if (p < P_BREAKB || p > P_BREAKC) { if (m >= MT_FIRST_ITEM) cleared[(y * 128 + x) >> 3] |= bitm[x & 7]; continue; }
        b = bitm[p - P_BREAKB];
        for (w = 0; w < NUM_WEAPONS; w++) if ((weapons_owned & bitm[w]) && (weapon_defs[w].breaks & b)) cleared[(y * 128 + x) >> 3] |= bitm[x & 7];
        if (p == P_BREAKY && HAS(AB_DASH)) cleared[(y * 128 + x) >> 3] |= bitm[x & 7];
    }
}
static FILE *route;
static void write_mem(const char *name, const unsigned char *p, int n) { fprintf(route, "mem %s ", name); while (n--) fprintf(route, "%02x", *p++); fprintf(route, "\n"); }
static void write_gear(void) {                  /* what he owns from here on */
    fprintf(route, "set abilities %d\nset weapons_owned %d\nset boss_dead 255\nset escape_on %d\n", abilities, weapons_owned, escape_on);
    write_mem("cleared", cleared, sizeof cleared);
}
static void write_route(int32_t n, const char *what, int shot) {
    static int32_t chain[400000]; int c = 0, i; const St *e = &nodes[n].s;
    for (; nodes[n].parent >= 0; n = nodes[n].parent) chain[c++] = n;
    fprintf(route, "keys ");
    if (getenv("RT")) for (i = c - 1; i >= 0 && i > c - 14; i--) { const St *q = &nodes[chain[i]].s; printf("H %d in%02x %d,%d g%d c%d\n", (c - i) * STEP, nodes[chain[i]].in, q->px, q->py, q->grounded, q->climbing); }
    while (c) { unsigned char in = nodes[chain[--c]].in;
        if (in == SHRINK) fprintf(route, "0002000200"); else for (i = 0; i < STEP; i++) fprintf(route, "%02x", in); }
    fprintf(route, "\nat %d %d %s\nshot shots/route_%02d.ppm\n", e->px, e->py, what, shot);
}
static int find(unsigned char m, int nth, int *x, int *y) {
    int i; for (i = 0; i < WORLD_W * WORLD_H; i++) if (world_map[i] == m && nth-- == 0) { *x = i % WORLD_W; *y = i / WORLD_W; return 1; } return 0;
}
int main(int argc, char **argv) {
    static const struct { unsigned char mt; const char *name; } stage[] = {
        { MT_FIRST_ITEM + 0, "EMBER FORM" }, { MT_FIRST_ITEM + 1, "SQUIBS" }, { MT_FIRST_ITEM + 3, "PUFF VALVE" }, { MT_FIRST_ITEM + 2, "CINDERS" },
        { MT_FIRST_ITEM + 4, "FAN WICK" }, { MT_FIRST_ITEM + 6, "KINDLE COIL" }, { MT_FIRST_ITEM + 5, "SOOT HOOKS" }, { MT_FIRST_ITEM + 7, "FLINT DASH" },
        { MT_FIRST_ITEM + 8, "MAINSPRING" }, { MT_FIRST_ITEM + 9, "OILSKIN" }, { MT_FIRST_ITEM + 10, "ARC LANCE" }, { MT_FIRST_ITEM + 11, "HEARTH KEY" },
        { MT_FIRST_ITEM + 12, "GHOSTLIGHT" }, { MT_FIRST_ITEM + 15, "THE HEARTH" } };
    St s; int x, y, i, fails = 0, quick = argc > 1 && !strcmp(argv[1], "--quick");
    cap = 12000000; nodes = malloc(cap * sizeof *nodes); hmask = (1u << 25) - 1; hash = malloc((hmask + 1ull) * sizeof *hash);
    route = fopen("tests/route.txt", "w");
    player_reset(); game_state = ST_PLAY; boss_dead = 0xFF; set_room(room_at(px, py)); open_blocks(); tap_dn = 0; get(&s); write_gear();
    if (argc > 1 && !strcmp(argv[1], "--escape")) { i = 0; abilities = 0xFF; weapons_owned = 0xFF; open_blocks(); find(MT_FIRST_ITEM + 15, 0, &x, &y); s.px = x * 16; s.py = y * 16; goto escape; }
    for (i = 0; i < (int)(sizeof stage / sizeof *stage); i++) {
        int32_t n; unsigned char k = stage[i].mt - MT_FIRST_ITEM; St at;
        find(stage[i].mt, 0, &x, &y);
        n = search(&s, x, y);
        printf("%-12s at %3d,%3d  %s  (%d states)\n", stage[i].name, x, y, n >= 0 ? "reached" : "NOT REACHED", (int)nn); fflush(stdout);
        if (n < 0) { fails++; break; }
        write_route(n, stage[i].name, i);
        at = nodes[n].s;
        if (item_effect[k] == FX_WEAPON) weapons_owned |= bitm[item_arg[k]]; else if (item_effect[k] == FX_ABILITY) abilities |= item_arg[k];
        open_blocks(); write_gear();
        if (!quick && k != 15) { n = search(&at, START_X, START_Y); if (n < 0) { printf("   ... NO WAY BACK to the surface\n"); fails++; } }
        s = at;
    }
escape:
    if (!fails) {                               /* every flask, satchel and lamp; then the escape */
        int total = 0, got = 0;
        St h = s;
        if (i) search(&s, -1, -1); else goto out;
        for (i = 0; i < WORLD_W * WORLD_H; i++) {
            unsigned char p = mt_prop[world_map[i]]; int cx = i % WORLD_W, cy = i / WORLD_W;
            if (p != P_ITEM && p != P_SAVE) continue;
            total++; if (seen_cell[cy][cx] || (cy + 1 < WORLD_H && seen_cell[cy + 1][cx])) got++; else { printf("   cannot touch %d,%d (metatile %d)\n", cx, cy, world_map[i]); fails++; }
        }
        printf("%d of %d items and lamps reachable with everything\n", got, total);
out:    escape_on = 1; open_blocks(); write_gear();
        for (i = 0; i < WORLD_W * WORLD_H; i++) if (mt_prop[world_map[i]] == P_EXIT) { x = i % WORLD_W; y = i / WORLD_W; }
        { int32_t n = search(&h, x, y), m = n, c = 0;
          if (n < 0) { int a = 999, b; for (b = WORLD_H - 1; b >= 0; b--) for (m = 48; m < 64; m++) if (seen_cell[b][m]) a = b;
              printf("THE ESCAPE IS BLOCKED (highest point in the flue: row %d)\n", a); fails++; }
          else { write_route(n, "STREET LAMP", 99); for (; nodes[m].parent >= 0; m = nodes[m].parent) c++; printf("escape route: %d frames = %d seconds of flawless play (limit %d)\n", c * STEP, c * STEP / 60, ESCAPE_SECONDS); } }
    }
    fclose(route);
    printf(fails ? "EXPLORE: FAILED\n" : "EXPLORE: the game can be finished\n");
    return fails != 0;
}
