/* This is a link-only resource probe, NOT a hardware entrypoint.
 * No startup, reset vectors, clocks, peripheral registers, or RF writes.
 * Never run or flash on a radio. */
#include "zapp.h"
#include "zfb.h"
#include "zsettings.h"
#include "zsync.h"
static zapp app;
static zsettings scratch;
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
 size_t n=zsettings_encode_parts(&app.channels,&app.radio,app.ui.daylight,staged,sizeof(staged));
 diagnostic=(unsigned)n;
 if(n&&zsettings_stage(&scratch,staged,n)){
  app.channels=scratch.channels;app.radio=scratch.radio;app.ui.daylight=scratch.daylight;
  app.ui.vfo=app.radio.active;app.ui.memory_mode=app.radio.mode[app.radio.active];app.rx=(zapp_rx_view){0};diagnostic++;
 }
 zsync_init(&sync_state,staged,sizeof(staged));
 diagnostic+=(unsigned)zsync_begin(&sync_state,0,1,1,n,0);
 for(;;){}
}
