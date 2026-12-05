#ifndef ZAPRS_H
#define ZAPRS_H
#include <stdint.h>
#include <stddef.h>
#define ZAPRS_CAPACITY 32
typedef struct {char call[10];int32_t lat_e6,lon_e6;uint64_t heard_utc;char symbol_table,symbol;uint8_t saved;} zaprs_station;
typedef struct {zaprs_station rows[ZAPRS_CAPACITY];uint8_t count;} zaprs_db;
/* AX.25 UI frame, FCS already checked and removed by the link layer.
 * Only uncompressed, unambiguous ! and = APRS positions supported.
 * No TX or audio demodulation. */
int zaprs_decode(const uint8_t *frame,size_t len,uint64_t now,zaprs_station*out);
void zaprs_init(zaprs_db *db);
int zaprs_update(zaprs_db *db,const zaprs_station*s);
int zaprs_save(zaprs_db *db,unsigned index,int save);
int zaprs_delete(zaprs_db *db,unsigned index);
/* Great-circle distance and initial bearing, requires valid own GPS fix. */
int zaprs_relative(int32_t own_lat,int32_t own_lon,const zaprs_station*s,double *km,double *bearing_deg);
#endif
