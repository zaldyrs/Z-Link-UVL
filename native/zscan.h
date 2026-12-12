#ifndef ZSCAN_H
#define ZSCAN_H
#include "zfactory.h"
#include "zrx.h"
/* Exclusive RX session, never run together with zruntime. All scan audio
 * intentionally muted; caller may resume a separate receiver session later.
 * Timer supplied by caller: monotonic milliseconds, no wrap within session.
 * 100 ms dwell is provisional software setting, not measured RF settling. */
typedef enum {ZSCAN_IDLE,ZSCAN_NEXT,ZSCAN_DWELL,ZSCAN_HIT,ZSCAN_FAULT} zscan_state;
typedef struct {
 zrx receiver;const ztyt_stream*factory;zrx_request current;
 uint32_t low,high,step;uint64_t last_ms,tuned_ms;
 uint16_t cursor;uint8_t state,kind,mode,have_time;
} zscan;
void zscan_init(zscan*);
int zscan_begin_range(zscan*,uint32_t low,uint32_t high,uint32_t step,zrx_mode);
int zscan_begin_factory(zscan*,const ztyt_stream*);
int zscan_step(zscan*,zboard*,const zrx_ops*,uint64_t now_ms);
int zscan_resume(zscan*,zboard*,const zrx_ops*);
int zscan_stop(zscan*,zboard*,const zrx_ops*);
#endif
