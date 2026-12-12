#ifndef ZAPP_H
#define ZAPP_H
#include "zui_draw.h"
#include "zgps.h"
#include "zsync.h"
#include "zchannel.h"
typedef enum {ZAPP_RX_NONE,ZAPP_RX_WAIT,ZAPP_RX_LIVE,ZAPP_RX_UNSUPPORTED,ZAPP_RX_FAULT} zapp_rx_state;
typedef struct {
 uint32_t hz;int16_t rssi_dbm;
 uint8_t state,side,narrow,squelch_open,muted,volume;
} zapp_rx_view;
typedef struct {
 zapp_rx_view rx;
 /* Borrowed read-only snapshots. Caller must keep these stable through draw. */
 const zsync_rx *sync;
 const int16_t *levels;
 uint32_t low_hz,step_hz;
 uint8_t bins,cursor,battery_known,battery_percent,bt_known,bt_connected;
 zui_state ui;
 zradio_state radio;
 zchannel_db channels;
 zaprs_db stations;
 /* Newest first, decoded position reports only. */
 zaprs_station recent[16];
 uint8_t recent_count;
 zgps_fix gps;
 zgps_motion motion;
 zsat_service_db satellite;
 uint64_t now;
 uint8_t clock_valid;
 double radar_range_km;
} zapp;
/* Caller owns application memory, canvas callbacks and immutable satellite buffers.
 * No RF, serial, flash or device-specific operations. */
/* Set one complete sweep, or clear it with a null pointer and zero count. */
int zapp_sweep(zapp*,uint32_t low,uint32_t step,const int16_t*dbm,size_t count);
void zapp_init(zapp*a);
void zapp_tick(zapp*a,uint64_t now);
int zapp_gps(zapp*a,const char*sentence,size_t len);
int zapp_aprs(zapp*a,const uint8_t*frame,size_t len);
int zapp_satellite(zapp*a,const uint8_t*t,size_t nt,const uint8_t*s,size_t ns);
void zapp_key(zapp*a,zui_key key);
void zapp_draw(const zapp*a,const zui_canvas*c);
#endif
