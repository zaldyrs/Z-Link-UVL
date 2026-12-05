#ifndef ZBK4829_BUS_H
#define ZBK4829_BUS_H
#include "zboard.h"
/* Read transport only. Datasheet DS-BK4829-E01 V1.0, 2.9/3.6.
 * Adapter must verify pin mapping, logic levels, timing and read polarity
 * before authorizing any physical access. No default register allowlist.
 * Callbacks synchronous: return 1 on success, else fault.
 * data_output drives the specified value atomically; data_input releases
 * SDATA without driving. delay_us must delay at least requested duration.
 * Exclusive bus ownership required; no concurrent ISR access. */
typedef struct {
 void *ctx;
 int (*select)(void *,uint8_t); /* 1 = SCN low, 0 = SCN high */
 int (*clock)(void *,uint8_t);
 int (*data_output)(void *,uint8_t);
 int (*data_input)(void *);
 int (*sample)(void *,uint8_t *);
 int (*delay_us)(void *,unsigned);
 int (*allow_read)(void *,uint8_t); /* pure policy, 1 allowed, 0 denied */
} zbk4829_ops;
typedef struct {uint8_t fault,cleanup_failed;} zbk4829_bus;
void zbk4829_init(zbk4829_bus *);
/* Return 1 read completed, 0 rejected, -1 fault. Output unchanged unless success.
 * Read command bit 7 high is corroborated on other BK4829 hardware, not on TYT.
 * allow_read must deny all access until board-specific evidence exists. */
int zbk4829_read(zbk4829_bus *,zboard *,const zbk4829_ops *,unsigned address,uint16_t *out);
#endif
