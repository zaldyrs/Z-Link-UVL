#include "zapp.h"
#include <stdio.h>
void zapp_init(zapp*a){
 if(!a)return;
 *a=(zapp){0};
 zui_init(&a->ui);zradio_init(&a->radio);zchannel_init(&a->channels);zaprs_init(&a->stations);
 a->radar_range_km=10;
}
void zapp_tick(zapp*a,uint64_t now){
 if(!a)return;
 if(!now||(a->clock_valid&&now<a->now)){
  a->gps=(zgps_fix){0};a->satellite=(zsat_service_db){0};zaprs_init(&a->stations);
  a->clock_valid=0;a->now=0;return;
 }
 a->now=now;a->clock_valid=1;
}
int zapp_gps(zapp*a,const char*s,size_t n){
 if(!a||!a->clock_valid)return 0;
 zgps_fix f;
 if(!zgps_decode_gga(s,n,a->now,&f))return 0;
 a->gps=f;return 1;
}
int zapp_aprs(zapp*a,const uint8_t*f,size_t n){
 if(!a||!a->clock_valid)return 0;
 zaprs_station s;
 return zaprs_decode(f,n,a->now,&s)&&zaprs_update(&a->stations,&s);
}
int zapp_satellite(zapp*a,const uint8_t*t,size_t nt,const uint8_t*s,size_t ns){
 if(!a||!a->clock_valid)return 0;
 zsat_service_db next;
 if(!zsat_service_open(&next,t,nt,s,ns,a->now))return 0;
 a->satellite=next;a->ui.selected=0;return 1;
}
void zapp_key(zapp*a,zui_key k){
 if(!a)return;
 if(k==ZKEY_PTT){a->ui.notice=ZUI_NOTICE_RX_ONLY;return;}
 if(a->ui.screen==ZUI_HOME&&k==ZKEY_VFO_MR){
  unsigned side=a->radio.active;
  if(side>1)return;
  if(a->radio.mode[side])a->radio.mode[side]=0;
  else{zchannel c;if(!zchannel_get(&a->channels,a->radio.memory[side],&c)){a->ui.notice=ZUI_NOTICE_NO_DATA;return;}a->radio.mode[side]=1;}
  a->ui.memory_mode=a->radio.mode[side];a->ui.notice=ZUI_NOTICE_NONE;return;
 }
 if(a->ui.screen==ZUI_RADAR&&(k==ZKEY_UP||k==ZKEY_DOWN)){
  static const double ranges[]={1,5,10,25,50,100};
  unsigned i=2;for(unsigned j=0;j<6;j++)if(a->radar_range_km==ranges[j])i=j;
  if(k==ZKEY_UP&&i<5)i++;
  if(k==ZKEY_DOWN&&i>0)i--;
  a->radar_range_km=ranges[i];return;
 }
 zui_key_event(&a->ui,k,a->clock_valid?&a->satellite:0,a->now);
 a->radio.active=a->ui.vfo;
 if(a->radio.active<=1)a->ui.memory_mode=a->radio.mode[a->radio.active];
 if(a->ui.screen==ZUI_RADAR||a->ui.screen==ZUI_GPS||a->ui.screen==ZUI_APRS||a->ui.screen==ZUI_MEMORY)
  a->ui.notice=ZUI_NOTICE_NONE;
}
static void label(const zui_canvas*c,int x,int y,const char*s,uint16_t color,unsigned scale){c->text(c->ctx,x,y,s,color,scale);}
static void freq(char*b,size_t n,uint32_t hz){snprintf(b,n,"%lu.%06lu",(unsigned long)(hz/1000000u),(unsigned long)(hz%1000000u));}
void zapp_draw(const zapp*a,const zui_canvas*c){
 if(!a||!c||!c->text||!c->rect)return;
 if(a->ui.screen==ZUI_MENU){zui_draw_menu(c,&a->ui);return;}
 if(a->ui.screen==ZUI_RADAR){
  zui_draw_radar(c,&a->ui,&a->stations,a->clock_valid&&zgps_fresh(&a->gps,a->now,10),a->gps.lat_e6,a->gps.lon_e6,a->radar_range_km,a->now);return;
 }
 uint16_t bg=a->ui.daylight?0xef9e:0x08a4,panel=a->ui.daylight?0xffff:0x1126,fg=a->ui.daylight?0x1106:0xefbf,accent=a->ui.daylight?0x03f3:0x46de;
 c->rect(c->ctx,0,0,240,320,bg);c->rect(c->ctx,0,0,240,28,panel);
 label(c,8,8,zui_screen_title(a->ui.screen),accent,1);
 c->rect(c->ctx,0,294,240,26,panel);label(c,8,302,"RX ONLY",fg,1);
 char b[40];
 if(a->ui.screen==ZUI_HOME){
  for(unsigned side=0;side<2;side++){
   zradio_state r=a->radio;r.active=(uint8_t)side;zchannel ch;
   int y=36+(int)side*108;
   c->rect(c->ctx,8,y,224,99,panel);
   snprintf(b,sizeof(b),"%c  %s",side?'B':'A',r.mode[side]?"MR":"VFO");label(c,16,y+8,b,side==r.active&&side==a->radio.active?accent:fg,1);
   if(zradio_current(&r,&a->channels,&ch)){freq(b,sizeof(b),ch.rx_hz);label(c,16,y+29,b,fg,3);label(c,16,y+64,ch.name,fg,1);}
   else label(c,16,y+29,"NO CHANNEL",fg,1);
  }
  label(c,8,250,a->clock_valid&&zgps_fresh(&a->gps,a->now,10)?"GPS FIX":"NO GPS FIX",accent,1);
  zchannel current;
  int matches=zradio_current(&a->radio,&a->channels,&current)&&a->rx.side==a->radio.active&&a->rx.hz==current.rx_hz&&a->rx.narrow==current.narrow;
  if(a->rx.state==ZAPP_RX_FAULT)label(c,8,270,"RX FAULT",0xf800,1);
  else if(matches&&a->rx.state==ZAPP_RX_LIVE){
   snprintf(b,sizeof(b),"%d dBm  SQL %s  VOL %u",(int)a->rx.rssi_dbm,a->rx.squelch_open?"OPEN":"CLOSED",(unsigned)a->rx.volume);
   label(c,8,270,b,accent,1);label(c,8,282,a->rx.muted?"MUTED":"AUDIO ON",fg,1);
  }else if(matches&&a->rx.state==ZAPP_RX_UNSUPPORTED)label(c,8,270,"RX UNSUPPORTED",fg,1);
  else if(matches&&a->rx.state==ZAPP_RX_WAIT)label(c,8,270,"RX WAIT - MUTED",fg,1);
  else label(c,8,270,"NO RX STATUS",fg,1);
 }else if(a->ui.screen==ZUI_SAT_LIST||a->ui.screen==ZUI_SAT_TRACK){
  zui_sat_view v;
  if(!a->clock_valid||!zui_satellite_view(&a->ui,&a->satellite,a->now,&v)){label(c,8,48,"NO VALID SAT DATA",fg,1);return;}
  label(c,8,48,v.service.id,accent,2);
  label(c,8,78,v.service.mode==1?"FM":"APRS",fg,1);
  freq(b,sizeof(b),v.tracking?v.position.corrected_rx_hz:v.service.rx_hz);label(c,8,108,b,fg,3);
  label(c,8,136,"RX MHz",fg,1);
  if(v.tracking){snprintf(b,sizeof(b),"AZ %u EL %d",v.position.az_cdeg/100,v.position.el_cdeg/100);label(c,8,165,b,accent,1);}
  else label(c,8,165,"NOT TRACKING",fg,1);
 }else if(a->ui.screen==ZUI_GPS){
  if(!a->clock_valid||!zgps_fresh(&a->gps,a->now,10)){label(c,8,48,"NO GPS FIX",fg,2);return;}
  snprintf(b,sizeof(b),"SATS %u",a->gps.satellites);label(c,8,48,b,accent,2);
  snprintf(b,sizeof(b),"LAT %ld e-6",(long)a->gps.lat_e6);label(c,8,84,b,fg,1);
  snprintf(b,sizeof(b),"LON %ld e-6",(long)a->gps.lon_e6);label(c,8,106,b,fg,1);
 }else if(a->ui.screen==ZUI_APRS){
  snprintf(b,sizeof(b),"STATIONS %u",a->stations.count);label(c,8,48,b,accent,2);
  for(unsigned i=0;i<a->stations.count&&i<10;i++)label(c,8,80+20*(int)i,a->stations.rows[i].call,fg,1);
 }else if(a->ui.screen==ZUI_MEMORY){
  unsigned row=0;
  for(unsigned i=0;i<ZCHANNEL_CAPACITY&&row<10;i++){
   zchannel ch;if(!zchannel_get(&a->channels,i,&ch))continue;
   snprintf(b,sizeof(b),"%03u %.15s",i+1,ch.name);label(c,8,42+22*(int)row++,b,fg,1);
  }
  if(!row)label(c,8,48,"NO CHANNELS",fg,1);
 }else if(a->ui.screen==ZUI_SETTINGS)label(c,8,48,a->ui.daylight?"DAYLIGHT":"DARK",accent,2);
 else label(c,8,48,"NOT AVAILABLE",fg,1);
}
