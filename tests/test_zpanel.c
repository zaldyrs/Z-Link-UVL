#include "zpanel.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static zapp app;
static uint16_t pixels[ZFB_WIDTH*16],full[ZFB_WIDTH*ZFB_HEIGHT];
typedef struct {unsigned strips,fail_strip,drop_strip;int inhibited,key_result,rx_result;zui_key key;zpanel_rx rx;} mock;
static int ok(void*p){(void)p;return 1;}
static int inhibit(void*p){((mock*)p)->inhibited=1;return 1;}
static int verify(void*p){return ((mock*)p)->inhibited;}
static int strip(void*p,unsigned y,unsigned rows,const uint16_t*buf,size_t n){
 mock*m=p;assert(y==m->strips*16&&rows==16&&n==ZFB_WIDTH*16);
 assert(!memcmp(buf,full+y*ZFB_WIDTH,n*sizeof(*buf)));
 m->strips++;
 if(m->drop_strip==m->strips)m->inhibited=0;
 return m->fail_strip!=m->strips;
}
static int key(void*p,zui_key*k){mock*m=p;*k=m->key;return m->key_result;}
static int status(void*p,zpanel_rx*r){mock*m=p;*r=m->rx;return m->rx_result;}
static void reset(zpanel*p,zboard*b,mock*m){
 *m=(mock){0};zboard_ops o={m,inhibit,verify,ok,ok,ok,ok,ok};
 zboard_init(b,&o);assert(zboard_start(b));zpanel_init(p);zapp_init(&app);
 memset(full,0,sizeof full);zfb f;assert(zfb_init(&f,full,ZFB_WIDTH*ZFB_HEIGHT,0,ZFB_HEIGHT));
 zui_canvas c=zfb_canvas(&f);zapp_draw(&app,&c);
}
int main(void){
 zpanel p;zboard b;mock m;zpanel_ops o={&m,strip,key,status};
 reset(&p,&b,&m);
 assert(zpanel_frame(&p,&b,&o,&app,pixels,ZFB_WIDTH*16));assert(m.strips==20);
 m.rx_result=1;m.rx=(zpanel_rx){-93,1,1};m.key_result=1;m.key=ZKEY_PTT;
 assert(zpanel_step(&p,&b,&o,&app)&&p.rx_valid&&p.rx.rssi_dbm==-93);
 assert(app.ui.notice==ZUI_NOTICE_RX_ONLY);
 m.key=ZKEY_MENU;assert(zpanel_step(&p,&b,&o,&app)&&app.ui.screen==ZUI_MENU);
 m.rx_result=0;m.key_result=0;assert(zpanel_step(&p,&b,&o,&app)&&!p.rx_valid);
 m.rx_result=1;m.rx.rssi_dbm=100;assert(!zpanel_step(&p,&b,&o,&app)&&p.io_fault&&b.state==ZBOARD_IDLE);
 assert(!zpanel_step(&p,&b,&o,&app));
 reset(&p,&b,&m);m.fail_strip=7;
 assert(!zpanel_frame(&p,&b,&o,&app,pixels,ZFB_WIDTH*16)&&m.strips==7&&p.io_fault);
 reset(&p,&b,&m);m.drop_strip=5;
 assert(!zpanel_frame(&p,&b,&o,&app,pixels,ZFB_WIDTH*16)&&m.strips==5&&b.state==ZBOARD_FAULT);
 reset(&p,&b,&m);assert(!zpanel_frame(&p,&b,&o,&app,pixels,1)&&!m.strips);
 reset(&p,&b,&m);m.key_result=1;m.key=(zui_key)99;
 assert(!zpanel_step(&p,&b,&o,&app)&&p.io_fault);
 reset(&p,&b,&m);m.rx_result=-1;
 assert(!zpanel_step(&p,&b,&o,&app)&&p.io_fault);
 puts("20 strips match full frame; keypad/PTT, RSSI, unavailable sample, invalid input, transfer failure and interlock loss PASS");
 return 0;
}
