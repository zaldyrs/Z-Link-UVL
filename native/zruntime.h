#ifndef ZRUNTIME_H
#define ZRUNTIME_H
#include "zrx.h"
#include "zpanel.h"
/* Single active RX path; no dual watch, satellite auto-tuning or TX.
 * Fresh session after board start. Caller must run steps regularly.
 * One key event then reconcile selected channel before sampling audio.
 * Render with zpanel_frame using the same app snapshot after each step.
 * No concurrent access or independent zpanel_step in this session. */
typedef struct {zrx receiver;zrx_request rejected;uint64_t last_ms;uint8_t rejected_valid,fault,have_time;} zruntime;
void zruntime_init(zruntime *);
int zruntime_step(zruntime *,zboard *,const zrx_ops *,const zpanel_ops *,zapp *);
/* Monotonic millisecond API: call expire before rendering/while idle and
 * step_at for timed service. Do not mix with untimed step. Returns 0 if
 * expired/never sampled, 1 if current, -1 on clock rollback or fault.
 * Cannot protect during a stalled CPU; real watchdog still required. */
int zruntime_expire(zruntime *,zboard *,const zrx_ops *,zapp *,uint64_t now_ms);
int zruntime_step_at(zruntime *,zboard *,const zrx_ops *,const zpanel_ops *,zapp *,uint64_t now_ms);
/* User audio controls; snapshots invalidated until next runtime step. */
int zruntime_volume(zruntime *,zboard *,const zrx_ops *,zapp *,unsigned);
int zruntime_mute(zruntime *,zboard *,const zrx_ops *,zapp *,unsigned);
#endif
