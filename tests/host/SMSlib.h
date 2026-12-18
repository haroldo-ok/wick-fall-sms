/* just enough of SMSlib to compile the game logic natively (tests/explore.c) */
#ifndef SMSLIB_HOST
#define SMSLIB_HOST
#define PORT_A_KEY_UP 1
#define PORT_A_KEY_DOWN 2
#define PORT_A_KEY_LEFT 4
#define PORT_A_KEY_RIGHT 8
#define PORT_A_KEY_1 16
#define PORT_A_KEY_2 32
#define SMS_getROMBank() 0
#define SMS_mapROMBank(n) ((void)(n))
#define XYtoADDR(x, y) 0
#define SMS_loadTileMapColumnatAddr(a, b, c) ((void)0)
#define SMS_loadTileMap(a, b, c, d) ((void)0)
#define SMS_setBGScrollX(a) ((void)0)
#define SMS_setBGScrollY(a) ((void)0)
#define SMS_setTileatXY(a, b, c) ((void)(c))
#define SMS_loadTiles(a, b, c) ((void)0)
#endif
