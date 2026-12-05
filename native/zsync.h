#ifndef ZSYNC_H
#define ZSYNC_H
#include <stdint.h>
#include <stddef.h>
#define ZSYNC_MAX_PAYLOAD 512u
#define ZSYNC_MAX_FRAME (20u+ZSYNC_MAX_PAYLOAD)
typedef struct {uint8_t*buffer;size_t capacity,total,received;uint32_t id,expected_crc;uint8_t active,complete,kind;} zsync_rx;
/* Staging buffer must be separate from live data. Local user authorization
 * is required to open a session. No transport, flash or RF operations.
 * kind 1 ZCFG, 2 ZSAT, 3 ZSRV. Completed bytes require format validation
 * and explicit application acceptance before activation. */
void zsync_init(zsync_rx*r,uint8_t*buffer,size_t capacity);
void zsync_abort(zsync_rx*r);
int zsync_begin(zsync_rx*r,int local_authorized,uint8_t kind,uint32_t id,size_t total,uint32_t crc);
int zsync_frame(zsync_rx*r,const uint8_t*frame,size_t len);
int zsync_finish(zsync_rx*r,uint32_t id);
uint32_t zsync_crc32(const uint8_t*p,size_t n);
#endif
