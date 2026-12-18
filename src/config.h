/* ===========================================================================
 * config.h - every engine number in one place.
 *
 * Units: positions are pixels; velocities and gravity are 1/16 pixel per
 * frame (so 16 = 1 px/frame); times are frames (60 per second on NTSC).
 * Weapons, enemies and bosses are tuned in tools/content.py instead.
 * ======================================================================== */
#ifndef CONFIG_H
#define CONFIG_H

/* ---------------------------------------------------------------- movement */
#define GRAV              4     /* added to fall speed every frame              */
#define MAXFALL         100     /* terminal fall speed                          */
#define WALK             24     /* run speed (1.5 px/frame)                     */
#define JUMP_V           74     /* jump launch speed: ~40 px high               */
#define JUMP_V_HI        90     /* ...with the Mainspring: ~60 px             */
#define SHORT_HOP_V      24     /* releasing jump early caps rise to this       */
#define CLIMB            20     /* ladder climb speed                           */
#define LADDER_JUMP_V    56     /* jumping off a ladder                         */
#define SLIDE_V          20     /* max fall speed while wall-sliding (Soot Hooks)    */
#define WALLJUMP_VX      34     /* sideways kick of a wall jump                 */
#define WALLJUMP_LOCK     7     /* frames the kick ignores the D-pad            */
#define DROP_THROUGH_T   12     /* frames one-way platforms are ignored         */
#define DASH_V           56     /* Flint Dash: dash speed (3.5 px/frame)        */
#define DASH_T           18     /* frames a dash lasts                          */
#define DASH_TAP_WINDOW  14     /* second tap within this many frames = dash    */

/* ---------------------------------------------------------------- player */
#define START_HP          30
#define ORB_HEAL          8     /* energy restored by an orb                    */
#define HURT_INVULN      70     /* invulnerability after a hit                  */
#define RESPAWN_INVULN   60
#define KNOCK_VX         32     /* knockback when hit                           */
#define KNOCK_VY         48
#define KNOCK_LOCK       10     /* frames knockback ignores the D-pad           */
#define HAZARD_BOUNCE    70     /* upward bounce off glass / water              */
#define SPIKE_DMG         8
#define WATER_DMG          8     /* black water (=) is deadly; the Oilskin stops both */
#define DEATH_FRAMES    110     /* explosion pause before respawning            */

/* ---------------------------------------------------------------- shots */
#define MAX_PB            6     /* player shots on screen at once (all weapons) */
#define MISSILE_START     2     /* missiles start this slow (px/frame), then speed up */
#define WAVE_AMP          3     /* wave beam: sideways swing (sin64 >> this)     */

/* ---------------------------------------------------------------- enemies */
#define MAX_EN            8     /* active enemies at once (incl. summons)        */
#define MAX_SUMMONS       3     /* summoned minions alive at once                */
#define MAX_ES           10     /* enemy shots at once                           */
#define ENEMY_SHOT_LIFE 150
#define HIT_FLASH         5     /* frames an enemy blinks (and can't be hit)     */
#define BOSS_DEATH_T    100     /* length of a boss's death explosion            */
#define BOSS_UPLOAD_STEP  4     /* boss tiles streamed into VRAM per frame       */
#define HOP_FRAMES       40     /* a hop lasts this long: (h*(40-h))/8 = 50 px high */
#define BOSS_HOP_FRAMES  36
#define CHARGE_REST      45     /* charger: frames stunned after hitting a wall  */
#define SPAWN_MARGIN      2     /* enemies wake up this many cells off screen     */
#define SPAWN_SCAN_EVERY 4     /* check 1/N of the spawn list each frame (power of 2) */
#define DESPAWN_MARGIN   80     /* ...and go back to sleep this many px off screen */

/* ---------------------------------------------------------------- pickups / fx */
#define MAX_ORB           4
#define ORB_LIFE        400
#define ORB_BLINK        90     /* orb blinks during its last N frames           */
#define MAX_EX            8     /* explosions at once                            */
#define EXPLODE_T        16
#define FLASH_HURT_COL 0x01     /* background flash colours (SMS RGB 00bbggrr)   */
#define FLASH_SAVE_COL 0x04
#define FLASH_HURT_T      4
#define FLASH_SAVE_T     12

/* ---------------------------------------------------------------- camera */
#define CAM_LEFT        104     /* player is kept between these screen columns   */
#define CAM_RIGHT       136
#define CAM_TOP          64     /* ...and these screen rows                      */
#define CAM_BOTTOM      112
#define CAM_MAX_STEP      7     /* must stay < 8: one new tile column/row a frame */

/* ---------------------------------------------------------------- ember form */
#define EMBER_HOP_V      54     /* an ember's little hop: ~22 px                */
#define EMBER_TAP_WINDOW 16     /* second DOWN within this many frames          */
#define DRAFT_V          72     /* how fast a draft lifts an ember              */
#define TOP_TALL        (-7)    /* top of Wick's hitbox above/below py          */
#define TOP_EMBER         3

/* ---------------------------------------------------------------- gadgets */
#define CHARGE_T         40     /* Kindle Coil: frames to a full charge         */
#define CHARGE_MULT       4     /* ...and how much harder it hits               */
#define CINDER_RADIUS    24     /* px: what a cinder's blast reaches            */
#define START_AMMO        5     /* squibs carried when they are found           */
#define AMMO_DROP         2

/* ---------------------------------------------------------------- the escape */
#define ESCAPE_SECONDS   90

/* ---------------------------------------------------------------- memory map */
#define GFX_BANK          2     /* shared tiles, sprites, boss art              */
#define MAP_BANK          3     /* the world map; kept mapped during play       */
#define HERO_BANK         4     /* every frame of Wick, streamed as he moves    */
#define PAGE_BANK         5     /* screens.c + text: CODE that runs from slot 2 */
#define TITLE_BANK        6
#define MUSIC_BANK        7     /* mapped by the sound interrupt, then restored */
/* zone graphics: ZONE_BANK0 + zone */

#endif
