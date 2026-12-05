#ifndef ZBK_STATUS_H
#define ZBK_STATUS_H
#include "zbk4829_bus.h"
#include "zrx.h"
/* Board-supplied, independently verified evidence required; no default map.
 * Half-dBm conversion: raw field * step_half_db + offset_half_db.
 * Evidence flags are assertions by the board integrator, NOT physical proof. */
typedef struct {
 uint8_t id_reg,rssi_reg,rssi_shift,step_half_db;
 uint16_t id_mask,id_expected,rssi_mask;
 int16_t offset_half_db;
 uint8_t board_verified,identity_verified,calibration_verified;
} zbk_profile;
typedef struct {
 zbk_profile profile;
 zbk4829_bus *bus;zboard *board;const zbk4829_ops *ops;
 void *squelch_ctx;
 int (*squelch)(void *,uint8_t *);
 uint8_t active,fault;
} zbk_status;
/* Fresh inactive object only; references must outlive session.
 * Squelch adapter 1 valid, 0 unavailable, other fault. No guessed register.
 * Return 1 activated, 0 rejected, -1 transport/identity fault. */
int zbk_status_open(zbk_status *,const zbk_profile *,zbk4829_bus *,zboard *,const zbk4829_ops *,void *,int (*)(void *,uint8_t *));
/* Pure conversion. 1 valid, 0 outside calibrated sanity range. */
int zbk_rssi_decode(const zbk_profile *,uint16_t,int16_t *);
int zbk_status_sample(void *,zrx_sample *);
#endif
