/* ===========================================================================
 * WICKFALL - an original exploration platformer for the Sega Master System.
 * devkitSMS / SMSlib / SDCC, on an extended Hollow Core engine.
 *
 * main.c: start-up, the game-state loop, the order of work in a frame, VBlank,
 * doorways between rooms and zones, and the escape timer.
 * ======================================================================== */
#include "game.h"

unsigned char game_state, frame_ct, state_timer, play_sub;
unsigned int play_seconds;
unsigned int keys, pressed, prev_keys;
unsigned char flash_t, flash_col, shake;
unsigned char item_screen_pending;
unsigned char escape_on, esc_sec, esc_sub;
unsigned char upd_ct;                         /* counts frames of play (the tests pace themselves by it) */
static unsigned char rng_s = 0x5A;

const unsigned char bitm[8] = { 1, 2, 4, 8, 16, 32, 64, 128 };
const signed char sin64[64] = {
    0, 6, 12, 19, 24, 30, 36, 41, 45, 49, 53, 56, 59, 61, 63, 64, 64, 64, 63, 61, 59, 56, 53, 49,
    45, 41, 36, 30, 24, 19, 12, 6, 0, -6, -12, -19, -24, -30, -36, -41, -45, -49, -53, -56, -59, -61,
    -63, -64, -64, -64, -63, -61, -59, -56, -53, -49, -45, -41, -36, -30, -24, -19, -12, -6 };

unsigned char rnd(void) {
    rng_s ^= rng_s << 3; rng_s ^= rng_s >> 5; rng_s ^= rng_s << 1;
    return rng_s;
}

/* read the pad once per frame; edges are detected here (not in the IRQ) so a
 * slow frame can never swallow a button press */
static void read_pad(void) {
    keys = SMS_getKeysStatus();
    pressed = keys & ~prev_keys; prev_keys = keys;
}
void frame_tick(void) { SMS_waitForVBlank(); read_pad(); }
void wait_button(unsigned char min_frames) {
    unsigned char t = 0;
    for (;;) {
        frame_tick();
        if (t < min_frames) { t++; continue; }
        if (pressed & (PORT_A_KEY_1 | PORT_A_KEY_2)) return;
    }
}

/* everything that touches VRAM, right after VBlank starts. The two unpaced
 * copies (sprite table, Wick's frame) go first, while the beam is safely away. */
static void vblank_work(void) {
    UNSAFE_SMS_copySpritestoSAT();
    hero_vblank(0);
    stream_vblank();
    boss_upload_vblank();
    if (flash_t) { flash_t--; SMS_setBGPaletteColor(0, flash_t ? flash_col : 0); }
    if ((frame_ct & 15) == 0) {          /* water shimmer: swap colours 14 and 15 */
        unsigned char a = (frame_ct & 16) ? 15 : 14;
        SMS_setBGPaletteColor(14, zone_palette[a]);
        SMS_setBGPaletteColor(15, zone_palette[a ^ 1]);
    }
}
static void show_frame(void) {
    draw_sprites();
    SMS_waitForVBlank();
    vblank_work();
}

/* ------------------------------------------------------------------ fades */
static unsigned char dim(unsigned char c, unsigned char n) {
    unsigned char r = c & 3, g = (c >> 2) & 3, b = (c >> 4) & 3;
    r = r > n ? r - n : 0; g = g > n ? g - n : 0; b = b > n ? b - n : 0;
    return r | (g << 2) | (b << 4);
}
void fade(const unsigned char *bg, unsigned char dark) {
    unsigned char i, a[16], s[16];
    for (i = 0; i < 16; i++) { a[i] = dim(bg[i], dark); s[i] = dim(spr_palette[i], dark); }
    SMS_waitForVBlank();
    SMS_loadBGPalette(a); SMS_loadSpritePalette(s);
    SMS_waitForVBlank(); SMS_waitForVBlank();
}

/* ------------------------------------------------------------------ pages and repaints */
void screen_off(void) {
    SMS_waitForVBlank();
    SMS_displayOff();
    SMS_initSprites(); SMS_finalizeSprites(); SMS_copySpritestoSAT();
    SMS_setBGScrollX(0); SMS_setBGScrollY(0);
    SMS_autoSetUpTextRenderer();               /* font into tiles 0..95 */
    SMS_loadBGPalette(zone_palette);
    SMS_loadSpritePalette(spr_palette);
    SMS_VRAMmemsetW(XYtoADDR(0, 0), 0, 32 * 28 * 2);
}
/* display is off on return; palettes are black if `dark` */
static void rebuild_view(void) {
    load_zone();
    hero_vblank(1);
    full_redraw();
}
void back_to_play(void) {
    SMS_waitForVBlank();
    SMS_displayOff();
    rebuild_view();
    SMS_loadBGPalette(zone_palette);
    SMS_displayOn();
}

/* ------------------------------------------------------------------ doorways */
static void change_room(unsigned char r) {
    unsigned char z = rooms[r].zone, n;
    int cx = px + 8, cy = py + 8;
    /* step Wick clear of the doorway, the way he was going */
    if (cx >= room_r) px = room_r + 8;
    else if (cx < room_l) px = room_l - 24;
    else if (cy >= room_b) py = room_b;
    else if (cy < room_t) { py = room_t - 20; if (!climbing && pvy > -64) pvy = -64; }
    pxf = pyf = 0; dash_t = 0;
    set_room(r);
    reset_actors();
    mark_explored();
    if (z == cur_zone) {                       /* same tiles: glide across */
        n = 64;
        do { frame_ct++; update_camera(); show_frame(); } while (cam_moved && --n);
    } else {                                   /* another zone: fade through black */
        for (n = 1; n < 4; n++) fade(zone_palette, n);
        SMS_displayOff();
        cur_zone = z;
        center_camera();
        rebuild_view();
        zone_music();
        draw_sprites(); SMS_copySpritestoSAT(); hero_vblank(1);
        fade(zone_palette, 3);
        SMS_displayOn();
        for (n = 2; n != 255; n--) fade(zone_palette, n);
    }
    prev_keys = keys;
}

/* ------------------------------------------------------------------ starting and dying */
static void enter_world(void) {                /* after px, py are set */
    pxf = pyf = 0; pvx = pvy = 0; climbing = sliding = kick_t = dash_t = knocked = 0;
    set_form(0);
    set_room(room_at(px + 8, py + 8));
    cur_zone = rooms[cur_room].zone;
    reset_actors();
    center_camera();
    zone_music(); music_on = 1; music_restart = 1;
    flash_t = 0; shake = 0;
    mark_explored();
    game_state = ST_PLAY;
    back_to_play();
}
static void new_game(void) {
    unsigned int i;
    player_reset();
    boss_dead = 0; escape_on = 0;
    for (i = 0; i < sizeof(cleared); i++) cleared[i] = 0;
    for (i = 0; i < sizeof(explored); i++) explored[i] = 0;
    play_seconds = 0; play_sub = 0;
}
static void reset_escape_clock(void) { esc_sec = ESCAPE_SECONDS; esc_sub = 60; }
void start_escape(void) {
    escape_on = 1; reset_escape_clock();
    save_x = px & ~15; save_y = py & ~15;      /* (in memory only: the battery keeps the last lamp) */
    zone_music(); music_restart = 1;
}
static void respawn(void) {
    px = save_x; py = save_y;
    hp = hp_max; ammo = ammo_max; invuln = RESPAWN_INVULN; on_save = 1;
    if (escape_on) reset_escape_clock();
    enter_world();
}

static void title(void) {
    unsigned char cont;
    escape_on = 0; boss_lock = 0;
    music_track = TRK_TITLE; music_on = 1; music_restart = 1;
    PAGE(cont = title_page());
    sfx(SFX_SAVE);
    new_game();
    if (cont) {
        load_game();
        SMS_waitForVBlank(); SMS_displayOff(); load_common_gfx(); SMS_VDPturnOnFeature(VDPFEATURE_LEFTCOLBLANK);
        respawn();
    } else {
        PAGE(story_page());
        SMS_waitForVBlank(); SMS_displayOff(); load_common_gfx(); SMS_VDPturnOnFeature(VDPFEATURE_LEFTCOLBLANK);
        enter_world();
    }
}

/* one frame of play */
static void play_frame(void) {
    unsigned char r;
    read_pad();
    frame_ct++;
    if (game_state == ST_PLAY) {
        if (SMS_queryPauseRequested()) { SMS_resetPauseRequest(); PAGE(map_page()); back_to_play(); return; }
        update_player(); upd_ct++;
        if (game_state == ST_WIN) return;
        if (item_screen_pending) {
            unsigned char m = item_screen_pending;
            item_screen_pending = 0;
            PAGE(item_page(m));
            back_to_play();
            return;
        }
        r = room_at(px + 8, py + 8);
        if (r != cur_room) {
            if (boss_lock) {                   /* nobody leaves */
                if (px < room_l) px = room_l;
                if (px > room_r - 16) px = room_r - 16;
            } else { change_room(r); return; }
        }
        update_enemies();
        update_bullets();
        if (++play_sub == 60) { play_sub = 0; play_seconds++; }
        if (escape_on && --esc_sub == 0) {
            esc_sub = 60;
            if ((esc_sec & 3) == 0) shake = 24;
            if (esc_sec <= 10) sfx(SFX_HIT);
            if (--esc_sec == 0 && game_state == ST_PLAY) kill_player();
        }
    } else {                                   /* ST_DEAD: let the burst play out */
        update_bullets();
        if (--state_timer == 0) { respawn(); return; }
    }
    update_camera();
    spawn_scan();
    if (shake) shake--;
    show_frame();
}

void main(void) {
    SMS_displayOff();
    SMS_VRAMmemsetW(0, 0, 16384);
    SMS_setBackdropColor(0);
    SMS_setSpriteMode(SPRITEMODE_TALL);
    SMS_VDPturnOnFeature(VDPFEATURE_SHIFTSPRITES);   /* lets sprites enter at the left edge */
    SMS_mapROMBank(MAP_BANK);
    sound_init();
    game_state = ST_TITLE;
    for (;;) {
        switch (game_state) {
        case ST_TITLE: title(); break;
        case ST_WIN:   PAGE(win_page()); game_state = ST_TITLE; break;
        default:       play_frame();           /* ST_PLAY, ST_DEAD */
        }
    }
}

SMS_EMBED_SEGA_ROM_HEADER(9999, 0);
SMS_EMBED_SDSC_HEADER_AUTO_DATE(1, 0, "Haroldo-OK & Claude", "Wickfall",
    "Relight the Great Hearth. An original exploration platformer. Built with devkitSMS & SMSlib.");
