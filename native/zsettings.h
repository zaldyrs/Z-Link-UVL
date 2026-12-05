#ifndef ZSETTINGS_H
#define ZSETTINGS_H
#include "zchannel.h"
#include <stddef.h>
#define ZSETTINGS_MAX_BYTES (20u+28u*2u+30u*ZCHANNEL_CAPACITY+8u)
typedef struct {zchannel_db channels;zradio_state radio;uint8_t daylight;} zsettings;
/* Buffer format uses explicit little-endian fields, not C struct layout.
 * CRC32 detects accidental corruption only. No device flash access.
 * Decode requires separate scratch space; destination unchanged on rejection. */
size_t zsettings_encode(const zsettings*s,uint8_t*out,size_t cap);
int zsettings_decode(zsettings*out,zsettings*scratch,const uint8_t*buf,size_t n);
#endif
