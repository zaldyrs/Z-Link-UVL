#ifndef ZSAT_NAVIGATION_H
#define ZSAT_NAVIGATION_H
#include <stddef.h>
#include <stdint.h>
/* Caller owns immutable validated storage and supplies trusted UTC.
 * No HAL, flash access, transmitter control or hardware assumptions. */
typedef struct { const uint8_t *data; size_t size; uint64_t valid_until; uint32_t count; } zsat_nav;
typedef struct { uint32_t norad, reference_rx_hz; uint64_t start_utc,end_utc; uint16_t max_el_cdeg,flags; } zsat_pass;
typedef struct { uint16_t az_cdeg; int16_t el_cdeg; int32_t range_rate_m_s,doppler_hz; uint32_t corrected_rx_hz; } zsat_position;
int zsat_nav_open(zsat_nav *nav,const uint8_t *data,size_t size,uint64_t now);
int zsat_nav_pass(const zsat_nav *nav,uint32_t index,uint64_t now,zsat_pass *out);
int zsat_nav_position(const zsat_nav *nav,uint32_t index,uint64_t now,zsat_position *out);
#endif
