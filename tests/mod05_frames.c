/* Synthetic inputs only. No startup, board support, or device addresses. */
#include "zapp.h"
#include "zfb.h"
#include <string.h>
static zapp app;
static uint16_t pixels[240*320];

const uint16_t *review_frame(unsigned scenario){
 static const zui_screen pages[]={ZUI_HOME,ZUI_MENU,ZUI_MEMORY,ZUI_SAT_LIST,
  ZUI_APRS,ZUI_RADAR,ZUI_GPS,ZUI_SPECTRUM,ZUI_SYNC,ZUI_SETTINGS};
 static const int16_t samples[]={-118,-90,-55,-115};
 static const zchannel ch={145500000,0,0,1,0,"TEST"};
 zapp_init(&app);
 zapp_tick(&app,100);
 app.ui.screen=pages[scenario%10];
 app.ui.daylight=scenario>=10;
 app.ui.zone=26;
 app.ui.menu=4;
 app.gps=(zgps_fix){.lat_e6=-6500000,.lon_e6=106800000,.altitude_mm=250500,
  .received_utc=100,.utc_ms_of_day=64260000,.valid=1,.satellites=8};
 app.motion=(zgps_motion){.received_utc=100,.utc_ms_of_day=64260000,
  .speed_centi_knots=1250,.course_cdeg=8440,.valid=1,.has_course=1};
 zaprs_station station={.call="N0CALL-7",.lat_e6=-6500000,.lon_e6=106816667,.heard_utc=98};
 if(!zaprs_update(&app.stations,&station)||!zchannel_save(&app.channels,0,&ch)||
    !zradio_set_vfo(&app.radio,0,&ch)||!zapp_sweep(&app,145000000,12500,samples,4))return NULL;
 app.recent[0]=station;app.recent_count=1;
 zfb fb;
 if(!zfb_init(&fb,pixels,240*320,0,320))return NULL;
 zui_canvas canvas=zfb_canvas(&fb);
 zapp_draw(&app,&canvas);
 return pixels;
}

#ifdef HOST_FRAMES
#include <stdio.h>
int main(void){
 for(unsigned i=0;i<20;i++){
  const uint16_t *p=review_frame(i);
  if(!p||fwrite(p,2,240*320,stdout)!=240*320)return 1;
 }
 return 0;
}
#endif
