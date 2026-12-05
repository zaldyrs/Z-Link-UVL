#ifndef ZTYT_REFERENCE_H
#define ZTYT_REFERENCE_H
#include <stdint.h>
#include <stddef.h>
#define ZTYT_CODEPLUG_BYTES 102400u
#define ZTYT_MEMORY_COUNT 1000u
typedef struct {const uint8_t *bytes;size_t size;} ztyt_view;
typedef struct {uint32_t rx_hz,tx_hz,offset_hz;uint16_t slot;uint8_t mode,rx_only,scan,tx_tone_type,tx_tone_index,rx_tone_type,rx_tone_index;char name[25];} ztyt_channel;
typedef struct {uint8_t rx_mode,theme,side1_short,side1_long,side2_short,side2_long,top_short,top_long;} ztyt_preferences;
/* Immutable raw 100 KiB factory codeplug only. No flash addresses for native OS,
 * no writes or hardware tuning. Frequency and mode values are metadata. */
int ztyt_open(ztyt_view*v,const uint8_t*b,size_t n);
int ztyt_memory(const ztyt_view*v,unsigned slot,ztyt_channel*out);
int ztyt_vfo(const ztyt_view*v,unsigned side,ztyt_channel*out);
int ztyt_prefs(const ztyt_view*v,ztyt_preferences*out);
#endif
