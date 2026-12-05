#ifndef ZSAT_SERVICE_H
#define ZSAT_SERVICE_H
#include "zsat_navigation.h"
typedef struct {zsat_nav nav;const uint8_t *services;size_t size;} zsat_service_db;
typedef struct {uint32_t norad,rx_hz,tx_hz;uint16_t ctcss_tenths;uint8_t mode;char id[16];} zsat_service;
/* Mode 1 = FM, 2 = APRS 1200 AFSK. TX is display information only.
 * Both buffers must remain immutable for the lifetime of the database. */
int zsat_service_open(zsat_service_db *db,const uint8_t *tracking,size_t tracking_size,const uint8_t *services,size_t services_size,uint64_t now);
int zsat_service_get(const zsat_service_db *db,uint32_t index,uint64_t now,zsat_service *out);
#endif
