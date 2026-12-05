#ifndef ZTYT_STREAM_H
#define ZTYT_STREAM_H
#include "ztyt_reference.h"
/* Callback reads codeplug-relative offsets, NOT MCU or physical SPI addresses.
 * Return 1 only for a complete read. Backing snapshot must remain immutable. */
typedef int (*ztyt_read_fn)(void *,uint32_t,void *,size_t);
typedef struct {ztyt_read_fn read;void *ctx;uint8_t layout;} ztyt_stream;
enum {ZTYT_ERROR=-1,ZTYT_EMPTY=0,ZTYT_OK=1};
int ztyt_stream_open(ztyt_stream *,ztyt_read_fn,void *);
unsigned ztyt_stream_groups(const ztyt_stream *);
/* Zero-based factory channel index. Metadata only, no tuning. */
int ztyt_stream_channel(const ztyt_stream *,unsigned,uint8_t record[48],uint8_t *scan);
/* kind: 0=zone, 1=scan. group and position are zero-based. */
int ztyt_stream_member(const ztyt_stream *,unsigned kind,unsigned group,unsigned position,uint16_t *channel);
int ztyt_stream_mask(const ztyt_stream *,unsigned kind,unsigned channel,uint32_t *membership);
int ztyt_stream_name(const ztyt_stream *,unsigned kind,unsigned group,char name[25]);
#endif
