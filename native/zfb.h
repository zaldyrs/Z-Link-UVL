#ifndef ZFB_H
#define ZFB_H
#include "zui_draw.h"
#define ZFB_WIDTH 240u
#define ZFB_HEIGHT 320u
/* Caller supplies storage for a horizontal strip, or entire frame.
 * A 16-row strip uses 7680 bytes instead of 153600 for full frame.
 * Re-render the same immutable application state for each strip. */
typedef struct {uint16_t *pixels;unsigned y,rows;} zfb;
int zfb_init(zfb*f,uint16_t*p,size_t capacity,unsigned y,unsigned rows);
zui_canvas zfb_canvas(zfb*f);
#endif
