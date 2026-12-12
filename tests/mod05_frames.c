/* Synthetic inputs only. No startup, board support, or device addresses. */
#include "zstock.h"
#include "zfb.h"
#include <string.h>
static zapp app;
static uint16_t pixels[240*320];

static zstock overlay;
static uint8_t snapshot[ZTYT_CODEPLUG_BYTES];
static int read_snapshot(void*ctx,uint32_t offset,void*out,size_t n){
 (void)ctx;
 if(offset>sizeof snapshot||n>sizeof snapshot-offset)return 0;
 memcpy(out,snapshot+offset,n);
 return 1;
}
static const uint16_t *factory_frame(unsigned scenario){
 memset(snapshot,255,sizeof snapshot);
 memset(snapshot+0xd000,0,125);
 memcpy(snapshot+0x16b00,"EDG1\x02",5);
 snapshot[0xd425]=(uint8_t)(scenario%2);
 snapshot[0xd000+124]=128;
 uint8_t*r=snapshot+999*48;
 for(unsigned i=0;i<4;i++)r[i]=(uint8_t)(145500000u>>(24-8*i));
 r[37]=0;memcpy(r+8,"LAST",5);
 snapshot[0x10000]=3;snapshot[0x10001]=231;
 snapshot[0x14000+999*4]=254;
 if(!zstock_open(&overlay,read_snapshot,NULL))return NULL;
 if(zstock_key(&overlay,ZKEY_RIGHT)!=ZSTOCK_HANDLED||
    zstock_key(&overlay,ZKEY_SELECT)!=ZSTOCK_HANDLED||
    zstock_key(&overlay,scenario<22?ZKEY_UP:ZKEY_SELECT)!=ZSTOCK_HANDLED)return NULL;
 if(!overlay.page_valid||!overlay.page.present[scenario<22?7:0])return NULL;
 zfb fb;
 if(!zfb_init(&fb,pixels,240*320,0,320))return NULL;
 zui_canvas canvas=zfb_canvas(&fb);
 if(!zstock_draw(&overlay,&canvas))return NULL;
 zstock_close(&overlay);
 return pixels;
}
const uint16_t *review_frame(unsigned scenario){
 if(scenario>=20)return factory_frame(scenario);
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
 for(unsigned i=0;i<24;i++){
  const uint16_t *p=review_frame(i);
  if(!p||fwrite(p,2,240*320,stdout)!=240*320)return 1;
 }
 return 0;
}
#endif
