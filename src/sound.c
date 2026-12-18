/* ===========================================================================
 * sound.c - four-voice music and sound effects on the SN76489 PSG.
 *
 * sound_isr() runs from the VDP frame interrupt, so the tempo is exact no
 * matter how long a game frame takes, and music plays through redraws.
 * Tracks live in ROM bank MUSIC_BANK: the interrupt maps it into slot 2 and
 * puts back whatever was there.
 *
 * Only the interrupt writes to the PSG. Game code posts single-byte requests:
 *   sfx(id)        an effect (the highest request in a frame wins)
 *   music_on       0 = silent        music_track   TRK_* (changing it restarts)
 *   music_restart  1 = play the current track from the top
 *
 * Channel 0 bass   1 lead   2 harmony, or an effect's tone   3 drums, or noise
 * A step is four bytes: bass, lead, harmony (0 hold, 255 off, else a note),
 * drum (1 kick, 2 snare, 3 hat). See tools/music.py.
 * ======================================================================== */
#include "game.h"

__sfr __at 0x7F psg_out;

/* requests (written by the game) */
volatile unsigned char music_on, music_track, music_restart, sfx_req;
/* player state (interrupt only) */
unsigned char music_step, music_t, playing, sfx_id, sfx_t;
static unsigned char bass_a, lead_a, harm_a, drum_a, used2, used3;
static const unsigned char *step_p;
unsigned int sound_ticks;          /* interrupts handled (tests read it) */

static void psg_tone(unsigned char ch, unsigned int p) {
    psg_out = 0x80 | (ch << 5) | (p & 0x0F);
    psg_out = (p >> 4) & 0x3F;
}
static void psg_vol(unsigned char ch, unsigned char att) { psg_out = 0x90 | (ch << 5) | (att & 0x0F); }
static void fx_tone(unsigned int p, unsigned char att) { psg_tone(2, p); psg_vol(2, att > 15 ? 15 : att); used2 = 1; }
static void fx_noise(unsigned char mode, unsigned char att) { psg_out = mode; psg_vol(3, att > 15 ? 15 : att); used3 = 1; }

void sfx(unsigned char id) { if (id > sfx_req) sfx_req = id; }
void zone_music(void) {
    static const unsigned char t[NZONES] = { TRK_GUTTERS, TRK_CLOCKWORKS, TRK_GLASSHOUSE, TRK_CISTERNS, TRK_FOUNDRY, TRK_NIGHTWELL };
    music_track = escape_on ? TRK_ESCAPE : t[cur_zone];
}

static const unsigned int arp[8] = { 254, 202, 170, 127, 101, 85, 64, 50 };

/* each effect: what to play on frame sfx_t, and when it ends */
static void sfx_frame(void) {
    unsigned char req = sfx_req, t;
    if (req) {                                  /* a higher effect, or one near its end, gives way */
        sfx_req = 0;
        if (req >= sfx_id || sfx_t > 6) { sfx_id = req; sfx_t = 0; }
    }
    used2 = used3 = 0;
    if (!sfx_id) return;
    t = sfx_t++;
    switch (sfx_id) {
    case SFX_JUMP:  fx_tone(330 - t * 28, 5 + t); t = t > 7; break;
    case SFX_SHOOT: fx_tone(60 + t * 30, 4 + t * 2); t = t > 4; break;
    case SFX_ZAP:   fx_tone(30 + t * 14, 3 + t); fx_noise(0xE4, 8 + t); t = t > 6; break;
    case SFX_HIT:   fx_noise(0xE5, 3 + t * 2); t = t > 5; break;
    case SFX_HURT:  fx_tone(300 + t * 40, 2 + (t >> 1)); fx_noise(0xE6, 4 + (t >> 1)); t = t > 17; break;
    case SFX_PICKUP: fx_tone(arp[(t >> 2) & 7], 4 + (t >> 2)); t = t > 22; break;
    case SFX_SAVE:  fx_tone(arp[(t >> 2) & 7] >> 1, 4 + (t >> 3)); t = t > 30; break;
    case SFX_BREAK: fx_noise(0xE6, 2 + (t >> 1)); t = t > 18; break;
    case SFX_BOOM:  fx_noise(0xE6 | (t & 1), 1 + (t >> 2)); fx_tone(700 + t * 5, 5 + (t >> 2)); t = t > 46; break;
    case SFX_DOOR:  fx_tone(t & 4 ? 620 : 500, 5 + (t >> 1)); fx_noise(0xE6, 6 + (t >> 1)); t = t > 15; break;
    default: t = 1;
    }
    if (t) sfx_id = 0;
}

static void music_frame(void) {
    if (music_restart || playing != music_track) {
        playing = music_track; music_restart = 0; music_step = 0; music_t = 0; step_p = track_data[playing];
        bass_a = lead_a = harm_a = drum_a = 15;
    }
    if (!music_on) bass_a = lead_a = harm_a = drum_a = 15;
    else {
        if (music_t == 0) {
            unsigned char n = step_p[0];
            if (n == 255) bass_a = 15; else if (n) { psg_tone(0, note_period[n]); bass_a = 4; }
            n = step_p[1];
            if (n == 255) lead_a = 15; else if (n) { psg_tone(1, note_period[n]); lead_a = 4; }
            n = step_p[2];
            if (n == 255) harm_a = 15; else if (n) { if (!used2) psg_tone(2, note_period[n]); harm_a = used2 ? 15 : 8; }
            n = step_p[3];
            if (n && !used3) { psg_out = n == 1 ? 0xE6 : n == 2 ? 0xE5 : 0xE4; drum_a = n == 3 ? 10 : 6; }
            step_p += 4;
            if (++music_step == MUS_STEPS) { music_step = 0; step_p = track_data[playing]; }
        } else {                                /* envelopes: each voice fades at its own pace */
            if ((sound_ticks & 7) == 0 && bass_a < 9) bass_a++;
            if ((sound_ticks & 7) == 4 && lead_a < 12) lead_a++;
            if ((sound_ticks & 3) == 1 && harm_a < 15) harm_a++;
            if (drum_a < 15) { drum_a += 2; if (drum_a > 15) drum_a = 15; }
        }
        if (++music_t >= track_speed[playing]) music_t = 0;
    }
    psg_vol(0, bass_a); psg_vol(1, lead_a);
    if (!used2) psg_vol(2, harm_a); else harm_a = 15;
    if (!used3) psg_vol(3, drum_a); else drum_a = 15;
}

/* called by SMSlib's interrupt routine once per frame */
static void sound_isr(void) {
    unsigned char b = SMS_getROMBank();
    sound_ticks++;
    sfx_frame();
    SMS_mapROMBank(MUSIC_BANK);
    music_frame();
    SMS_mapROMBank(b);
}

void sound_init(void) {
    unsigned char c;
    for (c = 0; c < 4; c++) psg_vol(c, 15);
    playing = 0xFF;
    SMS_setFrameInterruptHandler(sound_isr);
}
