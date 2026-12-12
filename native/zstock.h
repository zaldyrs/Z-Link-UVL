#ifndef ZSTOCK_H
#define ZSTOCK_H
#include "zapp.h"
#include "zfactory.h"

/* Source-level UI interface only. No vendor ABI, addresses or device operations.
 * The caller owns a stable read-only codeplug snapshot until close. Serialize
 * calls with zapp_tick and any feeds. Never use a live radio transaction as read.
 */
typedef struct {
 zapp app;
 ztyt_stream source;
 zfactory_page page;
 uint8_t open, page_valid;
} zstock;
typedef enum {
 ZSTOCK_FORWARD, /* caller retains this key */
 ZSTOCK_HANDLED,
 ZSTOCK_RETURN  /* close overlay and restore original screen */
} zstock_result;
int zstock_open(zstock*,ztyt_read_fn,void*);
void zstock_close(zstock*);
zstock_result zstock_key(zstock*,zui_key);
int zstock_draw(const zstock*,const zui_canvas*);
#endif
