#ifndef ZCHANNEL_H
#define ZCHANNEL_H
#include <stdint.h>
#define ZCHANNEL_CAPACITY 200
typedef struct {uint32_t rx_hz,tx_hz;uint16_t ctcss_tenths;uint8_t narrow,skip;char name[16];} zchannel;
typedef struct {zchannel entries[ZCHANNEL_CAPACITY];uint8_t used[ZCHANNEL_CAPACITY];uint16_t count;} zchannel_db;
typedef struct {zchannel vfo[2];uint16_t memory[2];uint8_t active,mode[2];} zradio_state;
/* Provisional FM VHF/UHF metadata only; no RF tuning, TX authorization or storage I/O. */
int zchannel_valid(const zchannel*c);
void zchannel_init(zchannel_db*d);
int zchannel_save(zchannel_db*d,unsigned slot,const zchannel*c);
int zchannel_get(const zchannel_db*d,unsigned slot,zchannel*out);
int zchannel_delete(zchannel_db*d,unsigned slot);
int zchannel_next(const zchannel_db*d,unsigned after,int direction,unsigned*out);
void zradio_init(zradio_state*s);
int zradio_set_vfo(zradio_state*s,unsigned side,const zchannel*c);
int zradio_select_memory(zradio_state*s,const zchannel_db*d,unsigned side,unsigned slot);
int zradio_current(const zradio_state*s,const zchannel_db*d,zchannel*out);
#endif
