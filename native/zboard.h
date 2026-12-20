#ifndef ZBOARD_H
#define ZBOARD_H
#include <stdint.h>
/* Abstract contract ONLY: no pin definitions, real hardware adapter or TX operation.
 * Callbacks return 1 on success. inhibit must be idempotent; verify_inhibit
 * must independently check the physical TX interlock in a future board port.
 * A failed callback cannot prove hardware safety. */
typedef struct {
 void *ctx;
 int (*inhibit)(void *);
 int (*verify_inhibit)(void *);
 int (*identify)(void *);
 int (*display_init)(void *);
 int (*rx_init_muted)(void *);
 int (*rx_stop)(void *);
 int (*display_stop)(void *);
} zboard_ops;
typedef enum {ZBOARD_IDLE,ZBOARD_READY,ZBOARD_FAULT,ZBOARD_IDENTITY_READY,ZBOARD_DISPLAY_READY} zboard_state;
typedef enum {ZBOARD_NONE,ZBOARD_BAD_OPS,ZBOARD_INHIBIT,ZBOARD_IDENTITY,ZBOARD_DISPLAY,ZBOARD_RX,ZBOARD_SHUTDOWN} zboard_error;
typedef struct {
 zboard_ops ops;zboard_state state;zboard_error error;
 uint8_t display_attempted,rx_attempted,cleanup_failed;
} zboard;
/* Fresh object only; no reinitialization while active. */
void zboard_init(zboard *,const zboard_ops *);
/* Staged commissioning for a future verified BSP. These call abstract
 * adapters only. No RF initialization before enable_rx. A physical interlock
 * must already be established independently before native startup.
 * Stage transitions recheck the interlock. Faults remain latched.
 * Regular RX/panel services still require full ZBOARD_READY. */
int zboard_start_minimal(zboard *);
int zboard_enable_display(zboard *);
int zboard_enable_rx(zboard *);
int zboard_poll_stage(zboard *);
/* Legacy all-stage startup for the full RX runtime. */
int zboard_start(zboard *);
int zboard_poll(zboard *);
int zboard_stop(zboard *);
#endif
