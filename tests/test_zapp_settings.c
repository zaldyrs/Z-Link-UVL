#include "zapp.h"
#include "zsettings.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static zapp a;
static zsettings src,dst,scratch;
static uint8_t buf[ZSETTINGS_MAX_BYTES],parts[ZSETTINGS_MAX_BYTES];
typedef struct{int rects,texts,freq,no_gps,station,local,speed,course,position;} capture;
static void rect(void*v,int x,int y,int w,int h,uint16_t col){
 capture*c=v;(void)col;assert(x>=0&&y>=0&&w>0&&h>0&&x+w<=240&&y+h<=320);c->rects++;
}
static void text(void*v,int x,int y,const char*s,uint16_t col,unsigned scale){
 capture*c=v;(void)col;assert(x>=0&&y>=0&&scale&&s&&x+strlen(s)*6*scale<=240&&y+7*scale<=320);c->texts++;
 if(!strcmp(s,"LOCAL 00:51:00"))c->local++;
 if(!strcmp(s,"SPEED 12.50 KT"))c->speed++;
 if(!strcmp(s,"COURSE 84.40 DEG TRUE"))c->course++;
 if(strstr(s,"00:01:40Z "))c->position++;
 if(!strcmp(s,"145.500000"))c->freq++;
 if(!strcmp(s,"NO GPS FIX"))c->no_gps++;
 if(!strcmp(s,"N0CALL-7"))c->station++;
}
static void addr(uint8_t*p,const char*s,unsigned ssid,unsigned end){
 size_t n=strlen(s);for(unsigned i=0;i<6;i++)p[i]=(uint8_t)((i<n?s[i]:' ')<<1);p[6]=(uint8_t)(0x60|(ssid<<1)|end);
}
static int receive(const char*body){
 unsigned sum=0;
 for(const char*p=body;*p;p++)sum^=(unsigned char)*p;
 char line[100];int n=snprintf(line,sizeof line,"$%s*%02X",body,sum);
 assert(n>0&&n<(int)sizeof line);
 return zapp_gps(&a,line,(size_t)n);
}
static void preferences(void){
 zapp_init(&a);
 assert(a.ui.zone==14&&zui_offset_minutes(23)==345&&zui_offset_minutes(34)==765);
 zapp_key(&a,ZKEY_MENU);zapp_key(&a,ZKEY_LEFT);zapp_key(&a,ZKEY_SELECT);
 assert(a.ui.screen==ZUI_SETTINGS);
 zapp_key(&a,ZKEY_DOWN);zapp_key(&a,ZKEY_RIGHT);
 assert(a.ui.shortcut[0]==5);
 zapp_key(&a,ZKEY_DOWN);zapp_key(&a,ZKEY_LEFT);
 assert(a.ui.shortcut[1]==2);
 zapp_key(&a,ZKEY_DOWN);zapp_key(&a,ZKEY_LEFT);
 assert(a.ui.zone==13&&zui_offset_minutes(a.ui.zone)==-60);
 zapp_key(&a,ZKEY_DOWN);
 for(unsigned i=1;i<=7;i++){
  assert(a.ui.visibility_item==i);
  zapp_key(&a,ZKEY_SELECT);zapp_key(&a,ZKEY_RIGHT);
 }
 assert(a.ui.hidden==0xfe);
 zapp_key(&a,ZKEY_BACK);zapp_key(&a,ZKEY_LEFT);assert(a.ui.menu==0);
 zapp_key(&a,ZKEY_RIGHT);assert(a.ui.menu==8);
 zapp_key(&a,ZKEY_PF1);assert(a.ui.screen==ZUI_GPS);
 zapp_key(&a,ZKEY_PF2);assert(a.ui.screen==ZUI_SAT_LIST);
 a.ui.screen=ZUI_RADAR;zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_APRS);
 zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_RADAR);
}
static void navigation(void){
 zapp_init(&a);
 char grid[7];
 assert(zgps_grid(0,0,grid)&&!strcmp(grid,"JJ00AA"));
 assert(zgps_grid(-90000000,-180000000,grid)&&!strcmp(grid,"AA00AA"));
 assert(zgps_grid(90000000,180000000,grid)&&!strcmp(grid,"RR99XX"));
 assert(!zgps_grid(90000001,0,grid)&&!grid[0]);
 zchannel ch={145500000,0,0,1,1,"SKIP"};
 assert(zchannel_save(&a.channels,199,&ch)&&zchannel_save(&a.channels,12,&ch));
 zchannel_db before=a.channels;
 zapp_key(&a,ZKEY_MENU);zapp_key(&a,ZKEY_RIGHT);zapp_key(&a,ZKEY_SELECT);
 assert(a.ui.channel==12);
 zapp_key(&a,ZKEY_UP);assert(a.ui.channel==199);
 zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_HOME&&a.radio.memory[0]==199);
 assert(a.radio.mode[0]&&!memcmp(&before,&a.channels,sizeof before));
 a.stations.count=2;zapp_key(&a,ZKEY_PF2);zapp_key(&a,ZKEY_LEFT);
 assert(a.ui.station==1);zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_RADAR);
 zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_APRS&&a.ui.station==1);
 int16_t samples[]={-100,-70,-90};
 assert(zapp_sweep(&a,145000000,12500,samples,3));
 assert(!zapp_sweep(&a,UINT32_MAX,1,samples,3)&&a.bins==3);
 a.ui.screen=ZUI_SPECTRUM;zapp_key(&a,ZKEY_RIGHT);assert(a.cursor==1);
 capture log={0};zui_canvas canvas={&log,rect,text};
 zsync_rx rx={.active=1,.received=5,.total=10};a.sync=&rx;
 const zui_screen screens[]={ZUI_HOME,ZUI_MEMORY,ZUI_SAT_LIST,ZUI_APRS,ZUI_RADAR,ZUI_GPS,ZUI_SPECTRUM,ZUI_SYNC,ZUI_SETTINGS};
 for(int theme=0;theme<2;theme++)for(unsigned i=0;i<9;i++){
  a.ui.daylight=theme;a.ui.menu=i;zapp_key(&a,ZKEY_MENU);zapp_draw(&a,&canvas);
  zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==screens[i]);zapp_draw(&a,&canvas);
  zapp_key(&a,ZKEY_PTT);assert(a.ui.notice==ZUI_NOTICE_RX_ONLY);
 }
 assert(zapp_sweep(&a,0,0,NULL,0)&&!a.bins);
}
int main(void){
 preferences();navigation();
 zapp_init(&a);assert(!a.clock_valid&&a.ui.screen==ZUI_HOME);
 zchannel ch={145500000,0,0,1,0,"TEST"};
 assert(zchannel_save(&a.channels,0,&ch)&&zradio_set_vfo(&a.radio,0,&ch));
 capture log={0};zui_canvas canvas={&log,rect,text};zapp_draw(&a,&canvas);assert(log.freq==1&&log.no_gps==1);
 zapp_key(&a,ZKEY_VFO_MR);assert(a.radio.mode[0]&&a.ui.memory_mode);
 zapp_key(&a,ZKEY_AB);assert(a.radio.active==1&&!a.ui.memory_mode);
 zapp_key(&a,ZKEY_AB);assert(a.radio.active==0&&a.ui.memory_mode);
 zapp_key(&a,ZKEY_PTT);assert(a.ui.notice==ZUI_NOTICE_RX_ONLY);
 zapp_tick(&a,100);
 const char*body="GNGGA,175100.250,0630.0000,S,10648.0000,E,1,08,0.9,250.5,M,0.0,M,,";
 unsigned cs=0;for(const char*p=body;*p;p++)cs^=(unsigned char)*p;
 char nmea[100];int n=snprintf(nmea,sizeof(nmea),"$%s*%02X",body,cs);
 assert(n>0&&zapp_gps(&a,nmea,(size_t)n)&&a.gps.valid);
 a.ui.screen=ZUI_GPS;a.ui.zone=26;
 assert(receive("GNRMC,175100,A,0630.0000,S,10648.0000,E,12.5,84.4,121226,,,A"));
 zapp_draw(&a,&canvas);assert(log.local==1&&log.speed==1&&log.course==1);
 assert(!receive("GNRMC,175100,A,0630.0000,S,10648.0000,E,12.5,360,121226,,,A"));
 assert(!zapp_gps(&a,"$GNRMC,175100,V,,,,,,,,,,N*ZZ",29));
 assert(receive("GNRMC,175101,A,0630.0000,S,10648.0000,E,12.5,84.4,121226,,,A"));
 zapp_draw(&a,&canvas);assert(log.speed==1&&log.course==1);
 assert(receive("GNRMC,175100,A,0630.0000,S,10648.0000,E,0,84.4,121226,,,A"));
 assert(!a.motion.has_course);
 assert(receive("GNRMC,175100,V,,,,,,,,,,N")&&!a.motion.valid&&a.gps.valid);
 uint8_t frame[64]={0};addr(frame,"APRS",0,0);addr(frame+7,"N0CALL",7,1);
 frame[14]=3;frame[15]=0xf0;const char*msg="!0630.00S/10649.00E>";
 memcpy(frame+16,msg,strlen(msg));assert(zapp_aprs(&a,frame,16+strlen(msg))&&a.stations.count==1);
 zapp_key(&a,ZKEY_PF2);zapp_draw(&a,&canvas);assert(log.station==1&&log.position==1);
 for(unsigned i=0;i<18;i++)assert(zapp_aprs(&a,frame,16+strlen(msg)));
 assert(a.recent_count==16&&a.stations.count==1);
 zapp_draw(&a,&canvas);assert(log.position==5);
 zapp_key(&a,ZKEY_PF1);zapp_key(&a,ZKEY_UP);assert(a.radar_range_km==25);
 zapp_draw(&a,&canvas);int no=log.no_gps;zapp_tick(&a,111);zapp_draw(&a,&canvas);assert(log.no_gps==no+1);
 zapp_tick(&a,99);assert(!a.clock_valid&&!a.gps.valid&&!a.stations.count&&!a.recent_count&&!a.recent[0].call[0]);
 src.channels=a.channels;src.radio=a.radio;src.daylight=1;
 size_t size=zsettings_encode(&src,buf,sizeof(buf));assert(size==114);
 assert(zsettings_encode_parts(&src.channels,&src.radio,src.daylight,parts,sizeof(parts))==size&&!memcmp(parts,buf,size));
 assert(zsettings_stage(&scratch,parts,size)&&scratch.radio.active==src.radio.active&&scratch.channels.count==src.channels.count);
 parts[size-1]^=1;assert(!zsettings_stage(&scratch,parts,size));
 assert(zsettings_decode(&dst,&scratch,buf,size)&&dst.daylight==1&&dst.radio.mode[0]==1);
 assert(zchannel_get(&dst.channels,0,&ch)&&ch.rx_hz==145500000);
 buf[size-1]^=1;assert(!zsettings_decode(&dst,&scratch,buf,size)&&dst.daylight==1);
 buf[size-1]^=1;assert(!zsettings_decode(&dst,&scratch,buf,size-1));
 assert(!zsettings_decode(&dst,&dst,buf,size));
 src.radio.memory[0]=1;assert(!zsettings_encode(&src,buf,sizeof(buf)));
 return 0;
}
