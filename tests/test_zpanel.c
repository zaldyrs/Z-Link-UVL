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
static int diag_strip(void*p,unsigned y,unsigned rows,const uint16_t*buf,size_t n){
 mock*m=p;assert(y==m->strips*16&&rows==16&&n==ZFB_WIDTH*16);
 memcpy(full+y*ZFB_WIDTH,buf,n*sizeof(*buf));m->strips++;
 if(m->drop_strip==m->strips)m->inhibited=0;
 return m->fail_strip!=m->strips;
}
static int forbidden_status(void*p,zpanel_rx*r){(void)p;(void)r;assert(!"RF status forbidden in display-only phase");return -1;}
static void diag_reset(zpanel_diag*d,zboard*b,mock*m){
 *m=(mock){0};zboard_ops bo={m,inhibit,verify,ok,ok,0,0,ok};
 zboard_init(b,&bo);assert(zboard_start_minimal(b)&&zboard_enable_display(b));zpanel_diag_init(d);
}
static void diagnostic_tests(void){
 zpanel_diag d;zboard b;mock m;zpanel_ops o={&m,diag_strip,key,forbidden_status};
 diag_reset(&d,&b,&m);
 assert(zpanel_diag_frame(&d,&b,&o,pixels,ZFB_WIDTH*16)&&m.strips==20);
 assert(full[4*ZFB_WIDTH+4]==0xf800&&full[4*ZFB_WIDTH+232]==0x07e0);
 assert(full[308*ZFB_WIDTH+4]==0x001f&&full[308*ZFB_WIDTH+232]==0xffff);
 assert(full[60*ZFB_WIDTH+20]==0xf800&&full[60*ZFB_WIDTH+60]==0x07e0&&full[60*ZFB_WIDTH+90]==0x001f);
 assert(full[60*ZFB_WIDTH+130]==0xffff&&full[60*ZFB_WIDTH+165]==0x0000&&full[60*ZFB_WIDTH+200]==0x8410);
 assert(!d.have_key&&!d.events&&!d.keys_seen&&!b.rx_attempted);
 m.key_result=1;m.key=ZKEY_MENU;assert(zpanel_diag_key(&d,&b,&o)&&d.have_key&&d.last_key==ZKEY_MENU&&d.keys_seen==1);
 m.key=ZKEY_PTT;assert(zpanel_diag_key(&d,&b,&o)&&d.last_key==ZKEY_PTT&&d.keys_seen==1&&d.events==2);
 m.key_result=0;assert(zpanel_diag_key(&d,&b,&o)&&d.events==2);
 m.key_result=1;m.key=ZKEY_PF2;d.events=UINT16_MAX;assert(zpanel_diag_key(&d,&b,&o)&&d.events==UINT16_MAX);
 assert(b.state==ZBOARD_DISPLAY_READY&&!b.rx_attempted);
 assert(zboard_stop(&b)&&!zpanel_diag_key(&d,&b,&o));
 diag_reset(&d,&b,&m);m.drop_strip=3;
 assert(!zpanel_diag_frame(&d,&b,&o,pixels,ZFB_WIDTH*16)&&d.io_fault&&m.strips==3&&b.state==ZBOARD_FAULT);
 diag_reset(&d,&b,&m);m.fail_strip=2;
 assert(!zpanel_diag_frame(&d,&b,&o,pixels,ZFB_WIDTH*16)&&d.io_fault&&m.strips==2&&!b.rx_attempted);
 diag_reset(&d,&b,&m);m.key_result=1;m.key=(zui_key)99;
 assert(!zpanel_diag_key(&d,&b,&o)&&d.io_fault&&!b.rx_attempted);
 diag_reset(&d,&b,&m);
 assert(!zpanel_diag_frame(&d,&b,&o,pixels,1)&&!m.strips&&d.io_fault);
 diag_reset(&d,&b,&m);m.inhibited=0;
 assert(!zpanel_diag_key(&d,&b,&o)&&d.io_fault&&b.state==ZBOARD_FAULT);
 puts("display-only RGB565 colors/orientation, key diagnostics, PTT blocked, failure and interlock loss PASS");
}
int main(void){
 diagnostic_tests();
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
