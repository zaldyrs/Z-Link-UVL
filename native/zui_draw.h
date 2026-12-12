#ifndef ZUI_DRAW_H
#define ZUI_DRAW_H
#include "zui.h"
#include "zaprs.h"
/* Coordinates are logical 240 x 320. Actual LCD/controller unknown.
 * Callbacks must clip or reject invalid coordinates and handle font rendering.
 * RGB565 values are logical colors; byte order belongs to display HAL. */
typedef struct {
 void *ctx;
 void (*rect)(void*,int,int,int,int,uint16_t);
 void (*text)(void*,int,int,const char*,uint16_t,unsigned);
} zui_canvas;
typedef struct {uint16_t bg,panel,line,fg,muted,cyan,green,amber,selection,error;} zui_palette;
zui_palette zui_colors(const zui_state*);
void zui_draw_menu(const zui_canvas*c,const zui_state*s);
void zui_draw_radar(const zui_canvas*c,const zui_state*s,const zaprs_db*d,int gps_valid,int32_t lat,int32_t lon,double radius_km,uint64_t now);
void zui_draw_satellite(const zui_canvas*c,const zui_state*s,const zsat_service_db*d,uint64_t now);
#endif
