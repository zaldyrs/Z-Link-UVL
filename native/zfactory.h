#ifndef ZFACTORY_H
#define ZFACTORY_H
#include "ztyt_stream.h"
#include "zrx_metadata.h"
#include "zui_draw.h"
#define ZFACTORY_PAGE_ROWS 8u
typedef struct {zrx_request rx;uint16_t channel;uint8_t scan;char name[25];} zfactory_channel;
typedef struct {zfactory_channel rows[ZFACTORY_PAGE_ROWS];uint8_t present[ZFACTORY_PAGE_ROWS];uint16_t first,total;uint8_t kind,group;} zfactory_page;
/* Return 1 valid RX metadata, 0 empty, -1 malformed/read failure.
 * Factory index 0..999. No writes, TX metadata or physical tuning. */
int zfactory_read(const ztyt_stream*,unsigned,zfactory_channel*);
/* kind 0=all 1000 channels, 1=zone, 2=scan list. Read up to eight fixed slots.
 * Group rows require matching membership bitmap. Output unchanged on failure. */
int zfactory_page_read(const ztyt_stream*,unsigned kind,unsigned group,unsigned first,zfactory_page*);
void zfactory_draw(const zfactory_page*,const zui_canvas*,unsigned daylight);
#endif
