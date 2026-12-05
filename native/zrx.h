#ifndef ZRX_H
#define ZRX_H
#include "zboard.h"
#include <stdint.h>
/* Factory metadata mode codes; no BK4829 register assumptions. */
typedef enum {ZRX_FM=0,ZRX_NFM=1,ZRX_AM=2,ZRX_NAM=3} zrx_mode;
typedef struct {uint32_t hz;zrx_mode mode;} zrx_request;
typedef struct {int16_t rssi_dbm;uint8_t squelch_open;} zrx_sample;
/* Synchronous single-threaded adapter. supports is a pure board policy check
 * (1 supported, 0 unsupported). All other callbacks return 1 on success
 * except sample: 0 unavailable, 1 valid, other fault. tune_muted must leave
 * receiver muted; volume maps 0..100 to the verified hardware's range.
 * No TX, PA, arbitrary registers or flash operation. */
typedef struct {
 void *ctx;
 int (*supports)(void *,const zrx_request *);
 int (*mute)(void *,uint8_t);
 int (*tune_muted)(void *,const zrx_request *);
 int (*volume)(void *,uint8_t);
 int (*sample)(void *,zrx_sample *);
} zrx_ops;
typedef struct {
 zrx_request tuned;zrx_sample last;
 uint8_t configured,valid,volume,user_muted,muted,fault;
} zrx;
/* Fresh session only after successful board startup (hardware starts muted).
 * Reinitialize after EVERY board stop/restart. No concurrent use. */
void zrx_init(zrx *);
/* Return 1 success, 0 rejected/unavailable, -1 fault. No hardware writes on
 * invalid/unsupported requests. Successful tune remains muted until poll. */
int zrx_tune(zrx *,zboard *,const zrx_ops *,zrx_request);
int zrx_volume(zrx *,zboard *,const zrx_ops *,unsigned);
int zrx_user_mute(zrx *,zboard *,const zrx_ops *,unsigned);
/* Mute and discard selected frequency/sample; preserve volume/user preference. */
int zrx_suspend(zrx *,zboard *,const zrx_ops *);
int zrx_poll(zrx *,zboard *,const zrx_ops *);
#endif
