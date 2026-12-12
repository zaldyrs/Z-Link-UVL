#include "zui_draw.h"
#include <assert.h>
#include <string.h>
typedef struct {unsigned rects,texts,station;int gps_error;} capture;
static void rect(void*v,int x,int y,int w,int h,uint16_t c){
 capture*d=v;assert(x>=0&&y>=0&&w>0&&h>0&&x+w<=240&&y+h<=320);d->rects++;
 if(w==5&&h==5&&c==0x47ab){assert(x==118&&y<143);d->station++;}
}
static void text(void*v,int x,int y,const char*s,uint16_t c,unsigned scale){
 capture*d=v;(void)c;assert(x>=0&&x<240&&y>=0&&y<320&&s&&scale);d->texts++;
 if(!strcmp(s,"NO GPS FIX"))d->gps_error=1;
}
int main(void){
 char value[16];
 zui_decimal(value,INT32_MIN,6);assert(!strcmp(value,"-2147.483648"));
 zui_decimal(value,INT32_MAX,0);assert(!strcmp(value,"2147483647"));
 zui_decimal(value,-1,6);assert(!strcmp(value,"-0.000001"));
 zui_decimal(value,0,2);assert(!strcmp(value,"0.00"));
 zui_decimal(value,12345,1);assert(!strcmp(value,"1234.5"));
 zui_decimal(value,1,7);assert(!value[0]);
 capture d={0};zui_canvas c={&d,rect,text};zui_state s={0};
 zui_draw_menu(&c,&s);assert(d.rects==21&&d.texts==21);
 zaprs_db db={0};zaprs_station p={0};strcpy(p.call,"TEST");p.lat_e6=10000;p.heard_utc=100;
 assert(zaprs_update(&db,&p));
 zui_draw_radar(&c,&s,&db,0,0,0,10,100);assert(d.gps_error&&d.station==0);
 zui_draw_radar(&c,&s,&db,1,0,0,10,100);assert(d.station==1);
 zui_draw_radar(&c,&s,&db,1,0,0,0.1,100);assert(d.station==1);
 return 0;
}
