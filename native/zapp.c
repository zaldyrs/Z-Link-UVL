#include "zapp.h"
#include <stdio.h>
int zapp_sweep(zapp*a,uint32_t low,uint32_t step,const int16_t*dbm,size_t count){
 if(!a)return 0;
 if(!count&&!dbm){a->levels=NULL;a->bins=a->cursor=0;return 1;}
 if(!dbm||!count||count>112||!low||!step||count-1>(UINT32_MAX-low)/step)return 0;
 a->levels=dbm;a->bins=(uint8_t)count;a->cursor=0;a->low_hz=low;a->step_hz=step;
 return 1;
}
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
  a->ui.station=0;a->clock_valid=0;a->now=0;return;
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
 if(a->ui.screen==ZUI_SAT_TRACK)a->ui.screen=ZUI_SAT_LIST;
 a->satellite=next;a->ui.selected=0;a->ui.filter=0;return 1;
}
/* Browsing includes scan-skipped memories. No writes to the channel database. */
static int browse(zapp*a,int step){
 unsigned slot=a->ui.channel%ZCHANNEL_CAPACITY;
 zchannel ch;
 for(unsigned n=0;n<ZCHANNEL_CAPACITY;n++){
  slot=(slot+ZCHANNEL_CAPACITY+step)%ZCHANNEL_CAPACITY;
  if(zchannel_get(&a->channels,slot,&ch)){a->ui.channel=(uint16_t)slot;return 1;}
 }
 return 0;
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
 if(a->ui.screen==ZUI_SPECTRUM&&a->bins){
  if(k==ZKEY_LEFT&&a->cursor)a->cursor--;
  if(k==ZKEY_RIGHT&&a->cursor+1<a->bins)a->cursor++;
 }
 if(a->ui.screen==ZUI_MEMORY){
  if(k==ZKEY_UP||k==ZKEY_DOWN){browse(a,k==ZKEY_DOWN?1:-1);return;}
  if(k==ZKEY_SELECT&&zradio_select_memory(&a->radio,&a->channels,a->radio.active,a->ui.channel))k=ZKEY_HOME;
 }
 if(a->ui.screen==ZUI_RADAR&&k==ZKEY_SELECT)k=ZKEY_PF2;
 if(a->ui.screen==ZUI_APRS&&k==ZKEY_SELECT)k=ZKEY_PF1;
 if(a->ui.screen==ZUI_APRS||a->ui.screen==ZUI_RADAR){
  unsigned count=a->stations.count;
  if(count&&count<=ZAPRS_CAPACITY){
   if(k==ZKEY_LEFT||k==ZKEY_RIGHT||(a->ui.screen==ZUI_APRS&&(k==ZKEY_UP||k==ZKEY_DOWN))){
    a->ui.station=(a->ui.station+(k==ZKEY_LEFT||k==ZKEY_UP?count-1:1))%count;
    return;
   }
  }
 }
 zui_key_event(&a->ui,k,a->clock_valid?&a->satellite:0,a->now);
 if(a->ui.screen==ZUI_MEMORY){
  zchannel ch;
  if(!zchannel_get(&a->channels,a->ui.channel,&ch))browse(a,1);
 }
 a->radio.active=a->ui.vfo;
 if(a->radio.active<=1)a->ui.memory_mode=a->radio.mode[a->radio.active];
 if(a->ui.screen==ZUI_RADAR||a->ui.screen==ZUI_GPS||a->ui.screen==ZUI_APRS||a->ui.screen==ZUI_MEMORY||
    a->ui.screen==ZUI_SPECTRUM||a->ui.screen==ZUI_SYNC)
  a->ui.notice=ZUI_NOTICE_NONE;
}
static void label(const zui_canvas*c,int x,int y,const char*s,uint16_t color,unsigned scale){c->text(c->ctx,x,y,s,color,scale);}
static void freq(char*b,size_t n,uint32_t hz){snprintf(b,n,"%lu.%06lu",(unsigned long)(hz/1000000u),(unsigned long)(hz%1000000u));}
static void spectrum(const zapp*a,const zui_canvas*c,zui_palette p){
 if(!a->levels||a->cursor>=a->bins){label(c,8,48,"NO RSSI SWEEP",p.muted,1);return;}
 unsigned peak=0;
 for(unsigned i=0;i<a->bins;i++){
  if(a->levels[i]>a->levels[peak])peak=i;
  int height=a->levels[i]+141;
  if(height<1)height=1;
  if(height>120)height=120;
  int x=224*i/a->bins;
  c->rect(c->ctx,8+x,190-height,224*(i+1)/a->bins-x-1,height,i==a->cursor?p.selection:p.cyan);
 }
 c->rect(c->ctx,8+224*peak/a->bins,60,3,5,p.amber);
 char b[40],f[20];
 freq(f,sizeof f,a->low_hz+peak*a->step_hz);
 snprintf(b,sizeof b,"PEAK %s %d DBM",f,a->levels[peak]);label(c,8,40,b,p.amber,1);
 freq(f,sizeof f,a->low_hz+a->cursor*a->step_hz);
 snprintf(b,sizeof b,"L/R %s %d DBM",f,a->levels[a->cursor]);label(c,8,210,b,p.fg,1);
 snprintf(b,sizeof b,"STEP %lu HZ",(unsigned long)a->step_hz);label(c,8,235,b,p.muted,1);
}
void zapp_draw(const zapp*a,const zui_canvas*c){
 if(!a||!c||!c->text||!c->rect)return;
 if(a->ui.screen==ZUI_MENU){zui_draw_menu(c,&a->ui);return;}
 if(a->ui.screen==ZUI_SAT_LIST||a->ui.screen==ZUI_SAT_TRACK){
  zui_draw_satellite(c,&a->ui,a->clock_valid?&a->satellite:0,a->now);return;
 }
 if(a->ui.screen==ZUI_RADAR){
  zui_draw_radar(c,&a->ui,&a->stations,a->clock_valid&&zgps_fresh(&a->gps,a->now,10),a->gps.lat_e6,a->gps.lon_e6,a->radar_range_km,a->now);return;
 }
 zui_palette p=zui_colors(&a->ui);
 uint16_t bg=p.bg,panel=p.panel,fg=p.fg,accent=p.selection;
 c->rect(c->ctx,0,0,240,320,bg);c->rect(c->ctx,0,0,240,28,panel);
 label(c,8,8,zui_screen_title(a->ui.screen),accent,1);
 c->rect(c->ctx,0,294,240,26,panel);label(c,8,302,a->ui.screen==ZUI_HOME?"MENU":"BACK",fg,1);
 label(c,184,302,"RX ONLY",fg,1);
 char b[40];
 if(a->ui.screen==ZUI_HOME){
  if(a->battery_known&&a->battery_percent<=100)snprintf(b,sizeof b,"BAT %u/100",a->battery_percent);
  else snprintf(b,sizeof b,"BAT --");
  label(c,166,8,b,fg,1);
  label(c,90,8,!a->bt_known?"BT --":a->bt_connected?"BT LINK":"BT OFFLINE",fg,1);
  for(unsigned side=0;side<2;side++){
   zradio_state r=a->radio;r.active=(uint8_t)side;zchannel ch;
   int y=36+(int)side*108;
   c->rect(c->ctx,8,y,224,99,panel);
   snprintf(b,sizeof(b),"%c  %s",side?'B':'A',r.mode[side]?"MR":"VFO");label(c,16,y+8,b,side==r.active&&side==a->radio.active?accent:fg,1);
   if(zradio_current(&r,&a->channels,&ch)){freq(b,sizeof(b),ch.rx_hz);label(c,16,y+29,b,fg,3);label(c,16,y+64,ch.name,fg,1);
    label(c,165,y+64,ch.narrow?"NARROW":"WIDE",fg,1);}
   else label(c,16,y+29,"NO CHANNEL",fg,1);
  }
  label(c,8,250,a->clock_valid&&zgps_fresh(&a->gps,a->now,10)?"GPS FIX":"NO GPS FIX",accent,1);
  zchannel current;
  int matches=zradio_current(&a->radio,&a->channels,&current)&&a->rx.side==a->radio.active&&a->rx.hz==current.rx_hz&&a->rx.narrow==current.narrow;
  if(a->rx.state==ZAPP_RX_FAULT)label(c,8,270,"RX FAULT",p.error,1);
  else if(matches&&a->rx.state==ZAPP_RX_LIVE){
   snprintf(b,sizeof(b),"%d dBm  SQL %s  VOL %u",(int)a->rx.rssi_dbm,a->rx.squelch_open?"OPEN":"CLOSED",(unsigned)a->rx.volume);
   label(c,8,270,b,accent,1);label(c,8,282,a->rx.muted?"MUTED":"AUDIO ON",fg,1);
  }else if(matches&&a->rx.state==ZAPP_RX_UNSUPPORTED)label(c,8,270,"RX UNSUPPORTED",fg,1);
  else if(matches&&a->rx.state==ZAPP_RX_WAIT)label(c,8,270,"RX WAIT - MUTED",fg,1);
  else label(c,8,270,"NO RX STATUS",fg,1);
 }else if(a->ui.screen==ZUI_GPS){
  if(!a->clock_valid||!zgps_fresh(&a->gps,a->now,10)){label(c,8,48,"NO GPS FIX",fg,2);return;}
  snprintf(b,sizeof(b),"SATS %u",a->gps.satellites);label(c,8,48,b,accent,2);
  snprintf(b,sizeof(b),"LAT %.6f",a->gps.lat_e6/1e6);label(c,8,84,b,fg,1);
  snprintf(b,sizeof(b),"LON %.6f",a->gps.lon_e6/1e6);label(c,8,106,b,fg,1);
  char grid[7];
  if(zgps_grid(a->gps.lat_e6,a->gps.lon_e6,grid))label(c,8,135,grid,accent,2);
  unsigned sec=a->gps.utc_ms_of_day/1000;
  snprintf(b,sizeof b,"UTC %02u:%02u:%02u",sec/3600,sec/60%60,sec%60);label(c,8,170,b,fg,1);
  snprintf(b,sizeof b,"ALT %.1f M",a->gps.altitude_mm/1000.0);label(c,8,192,b,fg,1);
 }else if(a->ui.screen==ZUI_APRS){
  snprintf(b,sizeof(b),"STATIONS %u",a->stations.count);label(c,8,48,b,accent,2);
  if(a->stations.count>ZAPRS_CAPACITY||a->ui.station>=a->stations.count)return;
  for(unsigned i=1;i<a->stations.count&&i<=4;i++){
   unsigned index=(a->ui.station+i)%a->stations.count;
   label(c,8,177+16*(int)i,a->stations.rows[index].call,p.muted,1);
  }
  const zaprs_station*s=&a->stations.rows[a->ui.station];
  label(c,8,80,s->call,fg,2);
  snprintf(b,sizeof b,"%.5f %.5f",s->lat_e6/1e6,s->lon_e6/1e6);label(c,8,110,b,fg,1);
  double km,bearing;
  if(a->clock_valid&&a->now>=s->heard_utc){
   snprintf(b,sizeof b,"AGE %llu S",(unsigned long long)(a->now-s->heard_utc));
   label(c,8,132,b,a->now-s->heard_utc>1800?p.amber:fg,1);
   if(zgps_fresh(&a->gps,a->now,10)&&zaprs_relative(a->gps.lat_e6,a->gps.lon_e6,s,&km,&bearing)){
    if(bearing>=0)snprintf(b,sizeof b,"%.2f KM %.1f DEG",km,bearing);
    else snprintf(b,sizeof b,"%.2f KM",km);
    label(c,8,160,b,accent,1);
   }else label(c,8,160,"NO GPS FIX",fg,1);
  }
  label(c,8,270,"L/R STATION   SELECT RADAR",fg,1);
 }else if(a->ui.screen==ZUI_MEMORY){
  unsigned row=0;
  for(unsigned i=a->ui.channel;i<ZCHANNEL_CAPACITY&&row<10;i++){
   zchannel ch;if(!zchannel_get(&a->channels,i,&ch))continue;
   snprintf(b,sizeof(b),"%03u %.15s",i+1,ch.name);label(c,8,42+22*(int)row++,b,i==a->ui.channel?accent:fg,1);
  }
  if(row)label(c,8,270,"UP/DOWN   SELECT MEMORY",fg,1);
  if(!row)label(c,8,48,"NO CHANNELS",fg,1);
 }else if(a->ui.screen==ZUI_SPECTRUM)spectrum(a,c,p);
 else if(a->ui.screen==ZUI_SYNC){
  label(c,8,48,!a->bt_known?"BT UNKNOWN":a->bt_connected?"BT CONNECTED":"BT DISCONNECTED",fg,1);
  const zsync_rx*r=a->sync;
  if(r&&(r->active||r->complete)&&r->total&&r->received<=r->total){
   label(c,8,80,r->complete?"STAGED - NOT APPLIED":"RECEIVING",accent,1);
   snprintf(b,sizeof b,"%lu / %lu BYTES",(unsigned long)r->received,(unsigned long)r->total);
   label(c,8,105,b,fg,1);
  }else label(c,8,80,"NO TRANSFER",p.muted,1);
  label(c,8,145,!a->satellite.services?"NO PASS DATA":
        a->now>=a->satellite.nav.valid_until?"PASS DATA EXPIRED":"PASS DATA LOADED",fg,1);
 }else if(a->ui.screen==ZUI_SETTINGS){
  label(c,8,48,a->ui.daylight?"DAYLIGHT":"DARK",accent,2);
  label(c,8,80,"SELECT THEME",fg,1);label(c,8,115,"Z-LINK MOD 0.5 HOST",p.muted,1);
 }
 else label(c,8,48,"NOT AVAILABLE",fg,1);
}
