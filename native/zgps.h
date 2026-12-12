#ifndef ZGPS_H
#define ZGPS_H
#include <stdint.h>
#include <stddef.h>
typedef struct {
 int32_t lat_e6,lon_e6,altitude_mm;
 uint64_t received_utc;
 uint32_t utc_ms_of_day;
 uint16_t hdop_centi;
 uint8_t quality,satellites,valid;
} zgps_fix;
/* Decode a checksum-verified GGA sentence, no UART or RTC access.
 * Caller supplies trusted reception time. A valid no-fix sentence clears output.
 * Return 1 for accepted GGA, 0 for malformed/unsupported sentence (output cleared). */
int zgps_decode_gga(const char *sentence,size_t len,uint64_t received_utc,zgps_fix*out);
typedef struct {
 uint64_t received_utc;
 uint32_t utc_ms_of_day,speed_centi_knots;
 uint16_t course_cdeg;
 uint8_t valid,has_course;
} zgps_motion;
int zgps_decode_rmc(const char*,size_t,uint64_t,zgps_motion*);
int zgps_grid(int32_t lat,int32_t lon,char out[7]);
int zgps_fresh(const zgps_fix*f,uint64_t now,uint32_t max_age_seconds);
#endif
