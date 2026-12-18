/* ===========================================================================
 * game.h - shared types, state and functions of WICKFALL.
 *
 *   main.c     start-up, the frame loop, VBlank work, room changes, the escape
 *   world.c    map lookups, rooms + zones, camera, nametable streaming, graphics
 *   player.c   Wick: movement, Ember Form, gadgets, pickups
 *   weapons.c  firing and moving shots, cinders (data: weapon_defs)
 *   enemies.c  spawning; the behaviour engine for enemies and bosses
 *   render.c   the sprite list, Wick's animation, the HUD
 *   sound.c    4-voice music and effects, played from the frame interrupt
 *   save.c     battery saves
 *   screens.c  title, story, item, map and ending pages (banked code, bank 5)
 *
 * Numbers: config.h. Weapons, items, enemies, text: tools/content.py.
 * ======================================================================== */
#ifndef GAME_H
#define GAME_H

#include "SMSlib.h"
#include "gen.h"
#include "content.h"
#include "config.h"

#define WORLD_PW  (WORLD_W * 16)
#define WORLD_PH  (WORLD_H * 16)

enum { ST_TITLE, ST_PLAY, ST_DEAD, ST_WIN };
/* higher numbers win when two effects want the sound channel (order = content.SFX) */
enum { SFX_NONE, SFX_JUMP, SFX_SHOOT, SFX_HIT, SFX_HURT, SFX_PICKUP, SFX_BREAK, SFX_BOOM, SFX_SAVE, SFX_ZAP, SFX_DOOR };

/* ------------------------------------------------------------------ types */
typedef struct {
    unsigned char type;          /* E_* (content.h); 0 = free slot */
    unsigned char sp;            /* spawn point it came from; 0xFF = summoned */
    unsigned char hp, flash, t;  /* hit points, hit-blink timer, frame counter */
    unsigned char st;            /* move state (hopping, charging...) */
    unsigned char a;             /* move counter (hop frame, orbit angle, heading...) */
    unsigned char acc;           /* sub-pixel speed accumulator (1/8 px) */
    unsigned char at;            /* attack timer */
    unsigned char ph;            /* current phase (bosses) */
    int x, y;                    /* sprite top-left, world pixels */
    int bx, by;                  /* home position */
    signed char dir;
    unsigned char ground_t;      /* frames until the floor under it is checked again */
    unsigned char tile;          /* sprite tile to draw this frame (0 = hidden) */
    const EnemyDef *d;           /* its row in enemy_defs */
    const Phase *p;              /* its current phase in phases[] */
} Enemy;
typedef struct { unsigned char life, w, t; int x, y, ox; signed char vx, vy; unsigned char dmg, big; } Bullet;
typedef struct { unsigned char life, dmg; int x, y; signed char vx, vy; } Shot;
typedef struct { unsigned char t; int x, y; } Boom;
typedef struct { unsigned int life; int x, y; unsigned char ammo; } Orb;
extern unsigned char es_live, pb_live, ex_live, orb_live;   /* how many of each are alive (0 = skip the loop) */

/* ------------------------------------------------------------------ main.c */
extern unsigned char game_state, frame_ct, state_timer, play_sub;
extern unsigned int play_seconds;
extern unsigned int keys, pressed, prev_keys;
extern unsigned char flash_t, flash_col, shake;
extern unsigned char item_screen_pending;
extern unsigned char escape_on, esc_sec, esc_sub;           /* the Hearth is lit: get out */
unsigned char rnd(void);
void frame_tick(void);                       /* wait a frame and read the pad */
void wait_button(unsigned char min_frames);
void screen_off(void);                       /* blank + font, ready to draw a page */
void back_to_play(void);                     /* repaint the game after a page */
void start_escape(void);
void fade(const unsigned char *bg, unsigned char dark);     /* 0 = full colour .. 3 = black */
extern const unsigned char bitm[8];
extern const signed char sin64[64];

/* ------------------------------------------------------------------ sound.c */
extern volatile unsigned char music_on, music_track, music_restart, sfx_req;
extern unsigned int sound_ticks;
void sfx(unsigned char id);
void zone_music(void);                       /* the tune for where we are */
void sound_init(void);

/* ------------------------------------------------------------------ world.c */
extern unsigned char cleared[WORLD_W * WORLD_H / 8];
extern unsigned char explored[GRID_W * GRID_H / 8];         /* one bit per screen */
extern unsigned int meta_tiles[NUM_MT * 4];                 /* the current zone's blocks, in RAM */
extern unsigned char frame_tile[NUM_FRAMES];                /* enemy frame -> sprite tile, this zone */
extern unsigned char zone_palette[16];
extern unsigned char cur_room, cur_zone, boss_lock;
extern int room_l, room_t, room_r, room_b;                  /* the room, in world pixels (r, b exclusive) */
extern int cam_x, cam_y, vram_cam_x, vram_cam_y;
extern unsigned char vscroll, col_pending, row_pending, redraw_n, cam_moved;
#define IS_SOLID(p) ((p) == P_SOLID || ((p) >= P_BREAKB && (p) <= P_DOOR))
unsigned char mt_at(unsigned char cx, unsigned char cy);
unsigned char prop_at(int x, int y);
unsigned char solid_at(int x, int y);
unsigned char room_at(int x, int y);
void set_room(unsigned char r);
void set_cleared(unsigned char cx, unsigned char cy);
void break_column(unsigned char cx, unsigned char cy, unsigned char p);
void redraw_hidden(void);                    /* gates / boss drops in this room changed */
void center_camera(void);
void update_camera(void);
void full_redraw(void);                      /* display must be off */
void stream_vblank(void);
void mark_explored(void);
void load_common_gfx(void);                  /* display off */
void load_zone(void);                        /* display off: tiles, blocks, palette, enemies of cur_zone */
void load_title_gfx(void);                   /* display off */

/* ------------------------------------------------------------------ player.c */
extern int px, py, pvx, pvy, save_x, save_y;
extern unsigned char pxf, pyf, facing, grounded, air_jumps, climbing, sliding, kick_t, drop_t, anim;
extern unsigned char dash_t, ember, charge_t, knocked;
extern signed char wall_dir, ptop;           /* ptop: top of the hitbox relative to py */
extern unsigned char ph;                     /* ...and its height */
extern unsigned char hp, hp_max, ammo, ammo_max, invuln, on_save, items_got;
extern unsigned char abilities;
#define HAS(ab) (abilities & (ab))
void update_player(void);
void hurt_player(int from_x, unsigned char dmg);
void kill_player(void);
void player_reset(void);
void set_form(unsigned char as_ember);

/* ------------------------------------------------------------------ weapons.c */
enum { AIM_FWD, AIM_UP, AIM_DIAG };
extern Bullet pb[MAX_PB];
extern unsigned char weapons_owned, cur_weapon, fire_cool;
void fire_weapon(unsigned char aim, unsigned char charged);
void drop_cinder(void);
void next_weapon(void);
void update_bullets(void);

/* ------------------------------------------------------------------ enemies.c */
extern Enemy en[MAX_EN];
extern Shot es[MAX_ES];
extern Boom ex[MAX_EX];
extern Orb orb[MAX_ORB];
extern unsigned char spawn_state[NUM_SPAWNS];
extern unsigned char boss_slot, boss_upload, boss_upload_off, boss_kind, boss_hp, boss_dying;
extern unsigned char boss_dead;              /* bit per boss */
void add_boom(int x, int y);
void damage_enemy(Enemy *e, unsigned char dmg, unsigned char weapon);
void update_enemies(void);
void spawn_scan(void);
void reset_actors(void);
void boss_upload_vblank(void);

/* ------------------------------------------------------------------ render.c */
void draw_sprites(void);
void hero_vblank(unsigned char force);       /* stream Wick's current frame */

/* ------------------------------------------------------------------ save.c */
unsigned char save_exists(void);
void save_game(void);
void load_game(void);
void save_erase(void);

/* ------------------------------------------------------------------ screens.c (bank PAGE_BANK) */
unsigned char title_page(void);              /* 1 = continue the saved game */
void story_page(void);
void item_page(unsigned char m);
void map_page(void);
void win_page(void);
#define PAGE(call) do { SMS_mapROMBank(PAGE_BANK); call; SMS_mapROMBank(MAP_BANK); } while (0)

#endif
