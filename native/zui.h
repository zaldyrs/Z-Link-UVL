#ifndef ZUI_H
#define ZUI_H
#include "zsat_service.h"
typedef enum { ZUI_HOME, ZUI_MENU, ZUI_MEMORY, ZUI_SAT_LIST, ZUI_SAT_TRACK, ZUI_APRS, ZUI_RADAR, ZUI_GPS, ZUI_SPECTRUM, ZUI_SYNC, ZUI_SETTINGS } zui_screen;
typedef enum { ZKEY_MENU, ZKEY_BACK, ZKEY_UP, ZKEY_DOWN, ZKEY_LEFT, ZKEY_RIGHT, ZKEY_SELECT, ZKEY_HOME, ZKEY_AB, ZKEY_VFO_MR, ZKEY_PF1, ZKEY_PF2, ZKEY_PTT } zui_key;
typedef enum { ZUI_NOTICE_NONE, ZUI_NOTICE_NO_DATA, ZUI_NOTICE_STALE, ZUI_NOTICE_RX_ONLY, ZUI_NOTICE_UNAVAILABLE } zui_notice;
typedef struct { zui_screen screen; zui_notice notice; uint32_t selected; uint8_t menu, vfo, memory_mode, daylight, filter, station; uint16_t channel; } zui_state;
typedef struct {zsat_pass pass;zsat_service service;zsat_position position;uint8_t valid, tracking;} zui_sat_view;
/* Abstract keys only. No physical pin mapping, RF or flash I/O. */
int zui_pass_matches(const zui_state*,const zsat_service_db*,uint32_t,uint64_t);
void zui_init(zui_state *s);
void zui_key_event(zui_state *s,zui_key k,const zsat_service_db *db,uint64_t now);
int zui_satellite_view(const zui_state*s,const zsat_service_db*db,uint64_t now,zui_sat_view*out);
const char *zui_screen_title(zui_screen screen);
#endif
