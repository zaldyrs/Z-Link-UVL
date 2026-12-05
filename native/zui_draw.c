#include "zui_draw.h"
#include <math.h>
#define PI 3.14159265358979323846
typedef struct {uint16_t bg,panel,line,fg,muted,cyan,green,amber;} palette;
static palette colors(const zui_state*s){
 if(s&&s->daylight)return (palette){0xef9e,0xffff,0xb5da,0x1106,0x534e,0x03f3,0x03e9,0x9300};
 return (palette){0x08a4,0x1126,0x320b,0xefbf,0x9537,0x46de,0x56d2,0xfe0b};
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
void zui_draw_menu(const zui_canvas*c,const zui_state*s){
 static const char*const titles[]={"Radio","Memory","Satellite","APRS","Radar","GPS","Spectrum","Bluetooth","Settings"};
 static const char*const tags[]={"VFO","CH","SAT","APRS","GPS","FIX","RSSI","BT","SYS"};
 if(!ready(c)||!s)return;
 palette p=colors(s);base(c,p,"Z-LINK MENU");
 for(unsigned i=0;i<9;i++){
  int x=8+(int)(i%3)*76,y=41+(int)(i/3)*81;
  r(c,x,y,70,73,i==s->menu?p.cyan:p.line);
  r(c,x+2,y+2,66,69,p.panel);
  t(c,x+8,y+15,tags[i],p.cyan,2);
  t(c,x+4,y+53,titles[i],p.fg,1);
 }
 t(c,186,302,"SELECT",p.cyan,1);
}
void zui_draw_radar(const zui_canvas*c,const zui_state*s,const zaprs_db*d,int gps_valid,int32_t lat,int32_t lon,double radius,uint64_t now){
 if(!ready(c)||!s)return;
 palette p=colors(s);base(c,p,"STATION RADAR");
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
 unsigned drawn=0;
 for(unsigned i=0;i<d->count;i++){
  const zaprs_station*a=&d->rows[i];double km,b;
  if(a->heard_utc>now||!zaprs_relative(lat,lon,a,&km,&b)||b<0||km>radius)continue;
  double z=km/radius*rr,v=b*PI/180;
  int x=cx+(int)lround(z*sin(v)),y=cy-(int)lround(z*cos(v));
  uint16_t color=now-a->heard_utc>1800?p.muted:(a->saved?p.amber:p.green);
  r(c,x-2,y-2,5,5,color);drawn++;
 }
 t(c,8,270,drawn?"STATIONS IN RANGE":"NO STATIONS IN RANGE",p.muted,1);
 t(c,186,302,"DETAIL",p.cyan,1);
}
