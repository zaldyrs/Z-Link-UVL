/* This is a link-only resource probe, NOT a hardware entrypoint.
 * No startup, reset vectors, clocks, peripheral registers, or RF writes.
 * Never run or flash on a radio. */
#include "zapp.h"
#include "zfb.h"
#include "zsettings.h"
#include "zsync.h"
static zapp app;
static zsettings cfg, scratch;
static uint8_t staged[ZSETTINGS_MAX_BYTES];
static uint16_t pixels[ZFB_WIDTH*16];
static zsync_rx sync_state;
static volatile unsigned diagnostic;
void zlink_link_probe(void){
 zapp_init(&app);
 zfb fb;
 if(zfb_init(&fb,pixels,sizeof(pixels)/sizeof(pixels[0]),0,16)){
  zui_canvas c=zfb_canvas(&fb);zapp_draw(&app,&c);
 }
 cfg.channels=app.channels;cfg.radio=app.radio;cfg.daylight=app.ui.daylight;
 size_t n=zsettings_encode(&cfg,staged,sizeof(staged));
 diagnostic=(unsigned)n;
 if(n)diagnostic+=(unsigned)zsettings_decode(&cfg,&scratch,staged,n);
 zsync_init(&sync_state,staged,sizeof(staged));
 diagnostic+=(unsigned)zsync_begin(&sync_state,0,1,1,n,0);
 for(;;){}
}
