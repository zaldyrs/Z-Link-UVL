#include "zapp.h"
#include "zfb.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint8_t track[56+32+32],service[64];
static uint16_t full[240*320],strip[240*16];
static zapp a;
static void w16(uint8_t*p,uint16_t n){p[0]=(uint8_t)n;p[1]=(uint8_t)(n>>8);}
static void w32(uint8_t*p,uint32_t n){w16(p,(uint16_t)n);w16(p+2,(uint16_t)(n>>16));}
static void w64(uint8_t*p,uint64_t n){w32(p,(uint32_t)n);w32(p+4,(uint32_t)(n>>32));}
static uint32_t crc(const uint8_t*p,size_t n){uint32_t c=0xffffffffu;while(n--){c^=*p++;for(unsigned i=0;i<8;i++)c=(c>>1)^((c&1u)?0xedb88320u:0u);}return c^0xffffffffu;}
static void fixture(void){
 memcpy(track,"ZSAT",4);w16(track+4,1);w16(track+6,56);w64(track+8,100);w64(track+16,1000);w64(track+24,900);
 w16(track+44,500);w16(track+46,15);w32(track+48,1);
 uint8_t*p=track+56;w32(p,27607);w32(p+4,436795000);w64(p+8,200);w64(p+16,300);w16(p+24,4500);w32(p+28,2);
 p+=32;w16(p+4,9000);w16(p+6,4500);w32(p+8,(uint32_t)-1000);w32(p+12,1457);
 p+=16;w32(p,100);w16(p+4,27000);w16(p+6,1000);w32(p+8,1000);w32(p+12,(uint32_t)-1457);
 w32(track+52,crc(track+56,sizeof track-56));
 memcpy(service,"ZSRV",4);w16(service+4,1);w16(service+6,32);w32(service+8,1);w32(service+12,sizeof track);w32(service+16,crc(track,sizeof track));w64(service+24,900);
 p=service+32;w32(p,27607);w32(p+4,436795000);w32(p+8,145850000);w16(p+12,670);p[14]=1;memcpy(p+16,"SO-50",5);
 w32(service+20,crc(service+32,32));
}
typedef struct{int preview,nominal,ended,waiting,no_data,pass,marker;} log_t;
static void rect(void*v,int x,int y,int w,int h,uint16_t color){log_t*l=v;assert(x>=0&&y>=0&&w>0&&h>0&&x+w<=240&&y+h<=320);if(w==7&&h==7&&color==0x47ab)l->marker++;}
static void text(void*v,int x,int y,const char*s,uint16_t color,unsigned scale){log_t*l=v;(void)color;assert(x>=0&&y>=0&&scale>0&&x+(int)(strlen(s)*6*scale)<=240&&y+(int)(7*scale)<=320);
 if(!strcmp(s,"PREVIEW ONLY - NO AUTO TUNE"))l->preview++;
 if(!strcmp(s,"NOMINAL RX MHZ"))l->nominal++;
 if(!strcmp(s,"PASS ENDED"))l->ended++;
 if(!strcmp(s,"WAITING FOR PASS"))l->waiting++;
 if(!strcmp(s,"NO VALID SAT DATA"))l->no_data++;
 if(!strcmp(s,"SO-50"))l->pass++;
}
static void render_check(void){
 zfb f;assert(zfb_init(&f,full,240*320,0,320));zui_canvas c=zfb_canvas(&f);zapp_draw(&a,&c);
 for(unsigned y=0;y<320;y+=16){assert(zfb_init(&f,strip,240*16,y,16));c=zfb_canvas(&f);zapp_draw(&a,&c);assert(!memcmp(strip,full+y*240,sizeof strip));}
}
int main(void){
 fixture();zapp_init(&a);zapp_tick(&a,150);assert(zapp_satellite(&a,track,sizeof track,service,sizeof service));
 a.ui.screen=ZUI_SAT_LIST;log_t l={0};zui_canvas c={&l,rect,text};zapp_draw(&a,&c);assert(l.pass==1);
 zapp_key(&a,ZKEY_RIGHT);assert(a.ui.filter==1&&a.ui.selected==0);
 zapp_key(&a,ZKEY_RIGHT);assert(a.ui.filter==2&&a.ui.notice==ZUI_NOTICE_NO_DATA);
 zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_SAT_LIST);render_check();
 zapp_key(&a,ZKEY_LEFT);assert(a.ui.selected==0&&a.ui.notice==ZUI_NOTICE_NONE);
 zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_SAT_TRACK);
 assert(zapp_satellite(&a,track,sizeof track,service,sizeof service));
 assert(a.ui.screen==ZUI_SAT_LIST&&!a.ui.filter);
 render_check();zapp_key(&a,ZKEY_SELECT);assert(a.ui.screen==ZUI_SAT_TRACK);
 l=(log_t){0};zapp_draw(&a,&c);assert(l.waiting&&l.nominal&&l.preview&&!l.marker);
 zapp_tick(&a,250);l=(log_t){0};zapp_draw(&a,&c);assert(l.marker&&l.preview&&!l.nominal);render_check();
 a.ui.daylight=1;render_check();
 zapp_tick(&a,300);l=(log_t){0};zapp_draw(&a,&c);assert(l.ended&&l.nominal&&!l.marker);
 zapp_tick(&a,900);l=(log_t){0};zapp_draw(&a,&c);assert(l.no_data&&!l.marker);
 puts("Native satellite list, standby, active prediction, LOS, stale data, strip equivalence PASS");return 0;
}
