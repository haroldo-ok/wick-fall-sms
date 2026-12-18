/* ===========================================================================
 * save.c - battery saves (cartridge RAM, mapped over slot 2).
 *
 * The list below says what is worth keeping. A save is: magic, version, the
 * listed variables in order, checksum. The sound interrupt maps ROM banks
 * into slot 2, so interrupts are off while cartridge RAM is visible.
 * ======================================================================== */
#include "game.h"

#define SAVE_VERSION 1
typedef struct { unsigned char *p; unsigned int n; } Field;
static const Field fields[] = {
    { cleared, sizeof(cleared) }, { explored, sizeof(explored) },
    { &abilities, 1 }, { &weapons_owned, 1 }, { &cur_weapon, 1 }, { &hp_max, 1 }, { &ammo_max, 1 },
    { &items_got, 1 }, { &boss_dead, 1 }, { (unsigned char *)&save_x, 2 }, { (unsigned char *)&save_y, 2 },
    { (unsigned char *)&play_seconds, 2 },
};
#define NFIELDS (sizeof(fields) / sizeof(fields[0]))

/* mode 0: check only   1: write   2: read into the game. Returns 1 if valid. */
static unsigned char transfer(unsigned char mode) {
    unsigned char *s = SMS_SRAM + 4, f, ok;
    unsigned int sum = 0x5A17;
    __asm__("di");
    SMS_enableSRAM();
    ok = SMS_SRAM[0] == 'W' && SMS_SRAM[1] == 'K' && SMS_SRAM[2] == 'F' && SMS_SRAM[3] == SAVE_VERSION;
    if (mode == 1) SMS_SRAM[0] = 0;              /* not valid until it is all written */
    if (ok || mode == 1) {
        for (f = 0; f < NFIELDS; f++) {
            unsigned char *p = fields[f].p;
            unsigned int n = fields[f].n;
            for (; n; n--, s++, p++) {
                if (mode == 1) *s = *p; else if (mode == 2) *p = *s;
                sum += *s; if (sum & 1) sum ^= 0x8810;
            }
        }
        if (mode == 1) {
            s[0] = sum; s[1] = sum >> 8;
            SMS_SRAM[1] = 'K'; SMS_SRAM[2] = 'F'; SMS_SRAM[3] = SAVE_VERSION; SMS_SRAM[0] = 'W';
            ok = 1;
        } else ok = s[0] == (unsigned char)sum && s[1] == (unsigned char)(sum >> 8);
    }
    SMS_disableSRAM();
    __asm__("ei");
    return ok;
}
unsigned char save_exists(void) { return transfer(0); }
void save_game(void) { transfer(1); }
void load_game(void) { transfer(2); }
void save_erase(void) {
    __asm__("di"); SMS_enableSRAM(); SMS_SRAM[0] = 0; SMS_disableSRAM(); __asm__("ei");
}
