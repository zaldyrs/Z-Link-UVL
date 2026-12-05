#ifndef ZPANEL_H
#define ZPANEL_H
#include "zboard.h"
#include "zapp.h"
#include "zfb.h"
/* Synchronous abstract I/O. No hardware pins or RF register programming.
 * RGB565 pixels in host-native uint16_t; adapter owns bus byte order.
 * key: 0=no event, 1=one debounced abstract press, other=failure.
 * rx_status returns 1 for valid sample, 0 for unavailable, other=failure.
 * All callbacks must finish in bounded time; no retained buffer pointers.
 * This interface cannot establish physical TX safety. */
typedef struct {int16_t rssi_dbm;uint8_t squelch_open,audio_muted;} zpanel_rx;
typedef struct {
 void *ctx;
 int (*strip)(void *,unsigned y,unsigned rows,const uint16_t *,size_t pixels);
 int (*key)(void *,zui_key *);
 int (*rx_status)(void *,zpanel_rx *);
} zpanel_ops;
typedef struct {zpanel_rx rx;uint8_t rx_valid,io_fault;} zpanel;
/* Initialize once while board inactive. App state immutable during frame. */
void zpanel_init(zpanel *);
int zpanel_frame(zpanel *,zboard *,const zpanel_ops *,const zapp *,uint16_t *,size_t capacity);
int zpanel_step(zpanel *,zboard *,const zpanel_ops *,zapp *);
#endif
