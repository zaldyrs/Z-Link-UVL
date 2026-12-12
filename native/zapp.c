#include "zapp.h"
#include <stdio.h>
#include <math.h>
#include <string.h>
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
  a->gps=(zgps_fix){0};a->motion=(zgps_motion){0};a->satellite=(zsat_service_db){0};zaprs_init(&a->stations);
  memset(a->recent,0,sizeof a->recent);a->recent_count=0;
  a->ui.station=0;a->clock_valid=0;a->now=0;return;
 }
 a->now=now;a->clock_valid=1;
}
int zapp_gps(zapp*a,const char*s,size_t n){
 if(!a||!a->clock_valid)return 0;
 zgps_fix f;
 if(zgps_decode_gga(s,n,a->now,&f)){
  a->gps=f;
  if(!f.valid)a->motion=(zgps_motion){0};
  return 1;
 }
 zgps_motion motion;
 if(!zgps_decode_rmc(s,n,a->now,&motion))return 0;
 a->motion=motion;return 1;
}
int zapp_aprs(zapp*a,const uint8_t*f,size_t n){
 if(!a||!a->clock_valid)return 0;
 zaprs_station s;
 if(!zaprs_decode(f,n,a->now,&s)||!zaprs_update(&a->stations,&s))return 0;
 if(a->recent_count<16)a->recent_count++;
 memmove(a->recent+1,a->recent,(a->recent_count-1)*sizeof s);
 a->recent[0]=s;
 return 1;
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
 if((a->ui.screen==ZUI_RADAR||a->ui.screen==ZUI_APRS)&&k==ZKEY_SELECT){
  a->ui.screen=a->ui.screen==ZUI_RADAR?ZUI_APRS:ZUI_RADAR;
  a->ui.notice=ZUI_NOTICE_NONE;
  return;
 }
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
static int32_t rounded_units(int32_t value,int32_t divisor){
 int32_t rem=value%divisor;
 return value/divisor+(rem>=divisor/2)-(rem<=-divisor/2);
}
static void station_position(char lat[16],char lon[16],const zaprs_station*s){
 zui_decimal(lat,rounded_units(s->lat_e6,10),5);
 zui_decimal(lon,rounded_units(s->lon_e6,10),5);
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
  char number[16];
  zui_decimal(number,a->gps.lat_e6,6);
  snprintf(b,sizeof(b),"LAT %s",number);label(c,8,84,b,fg,1);
  zui_decimal(number,a->gps.lon_e6,6);
  snprintf(b,sizeof(b),"LON %s",number);label(c,8,106,b,fg,1);
  char grid[7];
  if(zgps_grid(a->gps.lat_e6,a->gps.lon_e6,grid))label(c,8,135,grid,accent,2);
  unsigned sec=a->gps.utc_ms_of_day/1000;
  snprintf(b,sizeof b,"UTC %02u:%02u:%02u",sec/3600,sec/60%60,sec%60);label(c,8,170,b,fg,1);
  zui_decimal(number,rounded_units(a->gps.altitude_mm,100),1);
  snprintf(b,sizeof b,"ALT %s M",number);label(c,8,192,b,fg,1);
  unsigned local=(unsigned)((int)sec+86400+60*zui_offset_minutes(a->ui.zone))%86400;
  snprintf(b,sizeof b,"LOCAL %02u:%02u:%02u",local/3600,local/60%60,local%60);label(c,8,214,b,fg,1);
  const zgps_motion*m=&a->motion;
  if(m->valid&&m->received_utc<=a->now&&a->now-m->received_utc<=10&&m->utc_ms_of_day/1000==sec){
   zui_decimal(number,(int32_t)m->speed_centi_knots,2);
   snprintf(b,sizeof b,"SPEED %s KT",number);label(c,8,236,b,fg,1);
   if(m->has_course){
    zui_decimal(number,m->course_cdeg,2);
    snprintf(b,sizeof b,"COURSE %s DEG TRUE",number);label(c,8,258,b,fg,1);
   }
  }
 }else if(a->ui.screen==ZUI_APRS){
  snprintf(b,sizeof(b),"STATIONS %u",a->stations.count);label(c,8,48,b,accent,2);
  if(a->stations.count>ZAPRS_CAPACITY||a->ui.station>=a->stations.count)return;
  const zaprs_station*s=&a->stations.rows[a->ui.station];
  char lat[16],lon[16];
  unsigned rows=0;
  for(unsigned i=0;i<a->recent_count&&rows<4;i++){
   const zaprs_station*old=&a->recent[i];
   if(strcmp(old->call,s->call)||old->heard_utc>a->now)continue;
   unsigned sec=(unsigned)(old->heard_utc%86400);
   station_position(lat,lon,old);
   snprintf(b,sizeof b,"%02u:%02u:%02uZ %.10s %.10s",sec/3600,sec/60%60,sec%60,lat,lon);
   label(c,8,190+17*(int)rows++,b,p.muted,1);
  }
  label(c,8,80,s->call,fg,2);
  station_position(lat,lon,s);
  snprintf(b,sizeof b,"%s %s",lat,lon);label(c,8,110,b,fg,1);
  double km,bearing;
  if(a->clock_valid&&a->now>=s->heard_utc){
   uint64_t age=a->now-s->heard_utc;
   if(age>UINT32_MAX)snprintf(b,sizeof b,"AGE UNKNOWN");
   else snprintf(b,sizeof b,"AGE %lu S",(unsigned long)age);
   label(c,8,132,b,a->now-s->heard_utc>1800?p.amber:fg,1);
   if(zgps_fresh(&a->gps,a->now,10)&&zaprs_relative(a->gps.lat_e6,a->gps.lon_e6,s,&km,&bearing)){
    char distance[16],angle[16];
    zui_decimal(distance,(int32_t)lround(km*100),2);
    if(bearing>=0){
     zui_decimal(angle,(int32_t)lround(bearing*10)%3600,1);
     snprintf(b,sizeof b,"%.10s KM %.6s DEG",distance,angle);
    }else snprintf(b,sizeof b,"%s KM",distance);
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
  const zui_state*u=&a->ui;
  int offset=zui_offset_minutes(u->zone);
  unsigned magnitude=(unsigned)(offset<0?-offset:offset);
  for(unsigned i=0;i<5;i++){
   int y=40+36*(int)i;
   if(i==u->setting)c->rect(c->ctx,6,y,228,28,panel);
   if(i==0)snprintf(b,sizeof b,"THEME   %s",u->daylight?"DAYLIGHT":"DARK");
   else if(i<=2&&u->stock_keys)snprintf(b,sizeof b,"PF%u     TYT CONTROL",i);
   else if(i<=2)snprintf(b,sizeof b,"PF%u     %s",i,zui_item_name(u->shortcut[i-1]));
   else if(i==3)snprintf(b,sizeof b,"UTC     %c%02u:%02u",offset<0?'-':'+',magnitude/60,magnitude%60);
   else snprintf(b,sizeof b,"MENU    %s  %s",zui_item_name(u->visibility_item),
                 u->hidden&(1u<<u->visibility_item)?"HIDDEN":"SHOWN");
   label(c,12,y+10,b,i==u->setting?accent:fg,1);
  }
  label(c,8,228,"UP/DOWN ROW    L/R CHANGE",fg,1);
  if(u->setting==4)label(c,8,246,"SELECT SHOW/HIDE",accent,1);
  label(c,8,270,u->stock_keys?"Z-LINK MOD 0.5 REVIEW":"Z-LINK MOD 0.5 HOST",p.muted,1);
 }
 else label(c,8,48,"NOT AVAILABLE",fg,1);
}
