#include "zui_draw.h"
#include <math.h>
#include <stdio.h>
#define PI 3.14159265358979323846
typedef zui_palette palette;
palette zui_colors(const zui_state*s){
 if(s&&s->daylight)return (palette){0xef9e,0xffff,0xb5da,0x1106,0x534e,0x03f3,0x03e9,0x9300,0x03e9,0xb800};
 return (palette){0x62,0x1106,0x1479,0xffff,0xa5b9,0x1479,0x47ab,0xfe4a,0x1e35,0xfa28};
}
static int ready(const zui_canvas*c){return c&&c->rect&&c->text;}
static void r(const zui_canvas*c,int x,int y,int w,int h,uint16_t color){
 if(x<0){w+=x;x=0;}if(y<0){h+=y;y=0;}
 if(x+w>240)w=240-x;
 if(y+h>320)h=320-y;
 if(w>0&&h>0)c->rect(c->ctx,x,y,w,h,color);
}
static void t(const zui_canvas*c,int x,int y,const char*s,uint16_t color,unsigned scale){c->text(c->ctx,x,y,s,color,scale);}
static void base(const zui_canvas*c,palette p,const char*title){
 r(c,0,0,240,320,p.bg);r(c,0,0,240,28,p.panel);t(c,8,8,title,p.cyan,1);
 r(c,0,294,240,26,p.panel);t(c,8,302,"BACK",p.fg,1);
}
void zui_decimal(char out[16],int32_t value,unsigned places){
 if(places>6){out[0]=0;return;}
 uint32_t magnitude=value<0?0u-(uint32_t)value:(uint32_t)value;
 char reversed[12];
 unsigned used=0;
 do{
  if(places&&used==places)reversed[used++]='.';
  reversed[used++]=(char)('0'+magnitude%10);
  magnitude/=10;
 }while(magnitude||(places&&used<=places+1u));
 if(value<0)*out++='-';
 while(used)*out++=reversed[--used];
 *out=0;
}
void zui_draw_menu(const zui_canvas*c,const zui_state*s){

 static const char*const tags[]={"VFO","CH","SAT","APRS","GPS","FIX","RSSI","BT","SYS"};
 if(!ready(c)||!s)return;
 palette p=zui_colors(s);base(c,p,"Z-LINK MENU");
 for(unsigned i=0;i<9;i++){
  if(s->hidden&(1u<<i))continue;
  int x=8+(int)(i%3)*76,y=41+(int)(i/3)*81;
  r(c,x,y,70,73,i==s->menu?p.selection:p.line);
  r(c,x+2,y+2,66,69,p.panel);
  t(c,x+8,y+15,tags[i],p.cyan,2);
  t(c,x+4,y+53,zui_item_name(i),p.fg,1);
 }
 t(c,186,302,"SELECT",p.cyan,1);
}
void zui_draw_radar(const zui_canvas*c,const zui_state*s,const zaprs_db*d,int gps_valid,int32_t lat,int32_t lon,double radius,uint64_t now){
 if(!ready(c)||!s)return;
 palette p=zui_colors(s);base(c,p,"STATION RADAR");
 if(!gps_valid||lat< -90000000||lat>90000000||lon< -180000000||lon>180000000){t(c,40,140,"NO GPS FIX",p.amber,2);return;}
 if(!isfinite(radius)||radius<=0){t(c,30,140,"INVALID RANGE",p.amber,1);return;}
 const int cx=120,cy=143,rr=100;
 for(int ring=25;ring<=rr;ring+=25)for(int a=0;a<360;a+=2){
  double v=a*PI/180;r(c,cx+(int)lround(ring*sin(v)),cy-(int)lround(ring*cos(v)),1,1,p.line);
 }
 r(c,20,cy,201,1,p.line);r(c,cx,43,1,201,p.line);
 t(c,117,33,"N",p.fg,1);t(c,224,139,"E",p.fg,1);t(c,117,248,"S",p.fg,1);t(c,8,139,"W",p.fg,1);
 r(c,cx-3,cy-3,7,7,p.cyan);
 if(!d||d->count>ZAPRS_CAPACITY){t(c,8,270,"NO STATIONS",p.muted,1);return;}
 char info[40];
 if(radius>=0.05&&radius<100000){
  char range[16];zui_decimal(range,(int32_t)lround(radius*10),1);
  snprintf(info,sizeof info,"%s KM",range);t(c,170,8,info,p.fg,1);
 }
 unsigned drawn=0;
 for(unsigned i=0;i<d->count;i++){
  const zaprs_station*a=&d->rows[i];double km,b;
  if(a->heard_utc>now||!zaprs_relative(lat,lon,a,&km,&b)||b<0||km>radius)continue;
  double z=km/radius*rr,v=b*PI/180;
  int x=cx+(int)lround(z*sin(v)),y=cy-(int)lround(z*cos(v));
  uint16_t color=now-a->heard_utc>1800?p.muted:(a->saved?p.amber:p.green);
  if(i==s->station)r(c,x-4,y-4,9,9,p.selection);
  r(c,x-2,y-2,5,5,color);drawn++;
 }
 t(c,8,270,drawn?"STATIONS IN RANGE":"NO STATIONS IN RANGE",p.muted,1);
 if(s->station<d->count){
  const zaprs_station*station=&d->rows[s->station];
  snprintf(info,sizeof info,"L/R %.9s",station->call);t(c,72,302,info,p.fg,1);
 }
 t(c,186,302,"DETAIL",p.cyan,1);
}

static void sat_freq(char*b,size_t n,uint32_t hz){
 snprintf(b,n,"%lu.%06lu",(unsigned long)(hz/1000000u),(unsigned long)(hz%1000000u));
}
static void sat_clock(char*b,size_t n,uint64_t utc){
 unsigned min=(unsigned)((utc/60)%1440);
 snprintf(b,n,"%02u:%02uZ",min/60,min%60);
}
static void sat_delta(char*b,size_t n,uint64_t delta){
 if(delta>359999)snprintf(b,n,">99H");
 else snprintf(b,n,"%02u:%02u:%02u",(unsigned)(delta/3600),(unsigned)((delta/60)%60),(unsigned)(delta%60));
}
static void sky(const zui_canvas*c,palette p){
 for(int ring=22;ring<=66;ring+=22)for(int a=0;a<360;a+=3){
  double v=a*PI/180;r(c,120+(int)lround(ring*sin(v)),109-(int)lround(ring*cos(v)),1,1,p.line);
 }
 r(c,54,109,133,1,p.line);r(c,120,43,1,133,p.line);
 t(c,117,32,"N",p.muted,1);t(c,195,105,"E",p.muted,1);
 t(c,117,189,"S",p.muted,1);t(c,39,105,"W",p.muted,1);
 r(c,118,107,5,5,p.cyan);
}
void zui_draw_satellite(const zui_canvas*c,const zui_state*s,const zsat_service_db*d,uint64_t now){
 if(!ready(c)||!s)return;
 palette p=zui_colors(s);
 const char*title=s->filter==1?"PASSES - FM":s->filter==2?"PASSES - APRS":"SATELLITE PASSES";
 base(c,p,s->screen==ZUI_SAT_LIST?title:"SATELLITE PREVIEW");
 if(s->screen==ZUI_SAT_LIST){
  t(c,76,302,"L/R FILTER",p.fg,1);
  zsat_service first;
  if(d&&s->selected>=d->nav.count&&zsat_service_get(d,0,now,&first)){
   t(c,8,48,"NO MATCHING PASSES",p.amber,1);return;
  }
 }
 zui_sat_view v;
 if(!zui_satellite_view(s,d,now,&v)){
  t(c,8,48,"NO VALID SAT DATA",p.amber,1);
  t(c,8,68,"SYNC REQUIRED",p.muted,1);return;
 }
 char b[40],f[20],time[16];
 if(s->screen==ZUI_SAT_LIST){
  unsigned row=0;
  for(uint32_t idx=s->selected;idx<d->nav.count&&row<4;idx++){
   if(!zui_pass_matches(s,d,idx,now))continue;
   unsigned i=row++;
   zsat_pass pass;zsat_service service;
   if(!zsat_nav_pass(&d->nav,idx,now,&pass)||!zsat_service_get(d,idx,now,&service))break;
   int y=35+(int)i*63;
   r(c,7,y,226,57,idx==s->selected?p.selection:p.line);
   r(c,9,y+2,222,53,p.panel);
   t(c,15,y+7,service.id,idx==s->selected?p.cyan:p.fg,1);
   sat_clock(time,sizeof time,pass.start_utc);t(c,177,y+7,time,p.fg,1);
   sat_freq(f,sizeof f,service.rx_hz);snprintf(b,sizeof b,"%s %s",f,service.mode==1?"FM":"APRS");
   t(c,15,y+23,b,p.fg,1);
   snprintf(b,sizeof b,"MAX EL %u DEG",pass.max_el_cdeg/100u);t(c,15,y+40,b,p.muted,1);
   t(c,177,y+40,now>=pass.end_utc?"ENDED":now>=pass.start_utc?"NOW":"NEXT",now>=pass.end_utc?p.muted:p.green,1);
  }
  t(c,186,302,"SELECT",p.cyan,1);return;
 }
 t(c,8,32,v.service.id,p.cyan,1);
 sat_clock(time,sizeof time,v.pass.start_utc);snprintf(b,sizeof b,"AOS %s",time);t(c,8,48,b,p.fg,1);
 sat_clock(time,sizeof time,v.pass.end_utc);snprintf(b,sizeof b,"LOS %s",time);t(c,170,48,b,p.fg,1);
 sat_freq(f,sizeof f,v.service.tx_hz);
 unsigned tone=v.service.ctcss_tenths;
 if(tone)snprintf(b,sizeof b,"TX %s CTCSS %u.%u",f,tone/10,tone%10);
 else snprintf(b,sizeof b,"TX %s NO TONE",f);
 t(c,8,180,b,p.fg,1);
 sky(c,p);
 int active=v.tracking&&now<v.pass.end_utc&&v.position.el_cdeg>=0;
 if(active){
  double a=v.position.az_cdeg*PI/18000.0;
  double radius=66.0*(9000-v.position.el_cdeg)/9000.0;
  int x=120+(int)lround(radius*sin(a)),y=109-(int)lround(radius*cos(a));
  r(c,x-3,y-3,7,7,p.green);
  snprintf(b,sizeof b,"AZ %u EL %d",v.position.az_cdeg/100u,v.position.el_cdeg/100);
  t(c,8,199,b,p.cyan,1);
 }else t(c,8,199,now<v.pass.start_utc?"WAITING FOR PASS":"PASS ENDED",p.amber,1);
 r(c,7,211,226,78,p.panel);
 t(c,15,218,active?"PREDICTED RX MHZ":"NOMINAL RX MHZ",p.muted,1);
 sat_freq(f,sizeof f,active?v.position.corrected_rx_hz:v.service.rx_hz);t(c,15,233,f,p.fg,3);
 if(active)snprintf(b,sizeof b,"DOP %ld HZ",(long)v.position.doppler_hz);
 else snprintf(b,sizeof b,"%s",now<v.pass.start_utc?"AOS IN":"ENDED");
 t(c,15,262,b,p.cyan,1);
 if(active||now<v.pass.start_utc){
  sat_delta(time,sizeof time,(active?v.pass.end_utc:v.pass.start_utc)-now);t(c,165,262,time,p.fg,1);
 }
 t(c,15,277,"PREVIEW ONLY - NO AUTO TUNE",p.amber,1);
 t(c,168,302,"RX ONLY",p.fg,1);
}
