#include "zruntime.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static zapp a;
typedef struct {unsigned tunes,samples,queries,keys;int inhibited,muted,allow,key_result,sample_result;zui_key key;zrx_request tuned;} mock;
static int ok(void*p){(void)p;return 1;}
static int inhibit(void*p){((mock*)p)->inhibited=1;return 1;}
static int verify(void*p){return ((mock*)p)->inhibited;}
static int stop(void*p){((mock*)p)->muted=1;return 1;}
static int supports(void*p,const zrx_request*q){mock*m=p;m->queries++;return m->allow&&q->hz!=146000000;}
static int mute(void*p,uint8_t v){((mock*)p)->muted=v;return 1;}
static int tune(void*p,const zrx_request*q){mock*m=p;assert(m->muted);m->tuned=*q;m->tunes++;return 1;}
static int volume(void*p,uint8_t v){(void)v;assert(((mock*)p)->muted);return 1;}
static int sample(void*p,zrx_sample*s){mock*m=p;m->samples++;*s=(zrx_sample){-93,1};return m->sample_result;}
static int key(void*p,zui_key*k){mock*m=p;*k=m->key;m->keys++;int result=m->key_result;m->key_result=0;return result;}
static void press(mock*m,zui_key k){m->key=k;m->key_result=1;}
typedef struct {unsigned live,freq,unsupported,nostatus,fault;} capture;
static void rect(void*p,int x,int y,int w,int h,uint16_t c){(void)p;(void)x;(void)y;(void)w;(void)h;(void)c;}
static void text(void*p,int x,int y,const char*s,uint16_t c,unsigned scale){
 (void)x;(void)y;(void)c;(void)scale;capture*m=p;
 if(strstr(s,"-93 dBm"))m->live++;
 if(!strcmp(s,"145.506250"))m->freq++;
 if(!strcmp(s,"RX UNSUPPORTED"))m->unsupported++;
 if(!strcmp(s,"NO RX STATUS"))m->nostatus++;
 if(!strcmp(s,"RX FAULT"))m->fault++;
}
int main(void){
 mock m={0};m.allow=1;m.muted=1;m.sample_result=1;
 zboard b;zboard_ops bo={&m,inhibit,verify,ok,ok,ok,stop,ok};zboard_init(&b,&bo);assert(zboard_start(&b));
 zrx_ops ro={&m,supports,mute,tune,volume,sample};zpanel_ops po={&m,0,key,0};
 zruntime r;zruntime_init(&r);zapp_init(&a);
 zchannel va={145506250,0,0,1,0,"A"},vb={433500000,0,0,0,0,"B"},mem={146000000,0,0,0,0,"MEM"};
 assert(zradio_set_vfo(&a.radio,0,&va)&&zradio_set_vfo(&a.radio,1,&vb)&&zchannel_save(&a.channels,0,&mem));
 assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.tunes==1&&m.tuned.hz==va.rx_hz&&m.tuned.mode==ZRX_NFM&&a.rx.state==ZAPP_RX_LIVE);
 assert(zruntime_volume(&r,&b,&ro,&a,50)==1&&zruntime_mute(&r,&b,&ro,&a,0)==1&&m.muted);
 assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&!m.muted&&m.tunes==1);
 capture c={0};zui_canvas canvas={&c,rect,text};zapp_draw(&a,&canvas);assert(c.live==1&&c.freq==1);
 press(&m,ZKEY_AB);assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.tunes==2&&m.tuned.hz==vb.rx_hz&&a.rx.side==1&&a.rx.state==ZAPP_RX_LIVE);
 press(&m,ZKEY_PTT);assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.tunes==2&&a.ui.notice==ZUI_NOTICE_RX_ONLY);
 press(&m,ZKEY_VFO_MR);unsigned old_samples=m.samples;
 assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&a.rx.state==ZAPP_RX_UNSUPPORTED&&m.muted&&m.samples==old_samples&&!r.receiver.configured);
 unsigned queries=m.queries;assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.queries==queries);
 c=(capture){0};zapp_draw(&a,&canvas);assert(c.unsupported==1&&!c.live);
 press(&m,ZKEY_VFO_MR);assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.tunes==3&&!m.muted);
 m.sample_result=0;assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&a.rx.state==ZAPP_RX_WAIT&&m.muted);
 m.sample_result=1;assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&a.rx.state==ZAPP_RX_LIVE);
 zapp_key(&a,ZKEY_AB);c=(capture){0};zapp_draw(&a,&canvas);assert(!c.live&&c.nostatus);
 assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.tunes==4);
 a.radio.vfo[0]=(zchannel){0};assert(zruntime_step(&r,&b,&ro,&po,&a)==1&&m.muted&&a.rx.state==ZAPP_RX_NONE);
 /* Timed service and expiration: a held stale sample must never remain live. */
 assert(zradio_set_vfo(&a.radio,0,&va));
 assert(zruntime_step_at(&r,&b,&ro,&po,&a,1000)==1&&a.rx.state==ZAPP_RX_LIVE);
 assert(zruntime_expire(&r,&b,&ro,&a,1500)==1&&a.rx.state==ZAPP_RX_LIVE);
 assert(zruntime_expire(&r,&b,&ro,&a,1501)==0&&m.muted&&a.rx.state==ZAPP_RX_NONE);
 assert(zruntime_step_at(&r,&b,&ro,&po,&a,1502)==1&&a.rx.state==ZAPP_RX_LIVE);
 assert(zruntime_expire(&r,&b,&ro,&a,1501)==-1&&r.fault&&a.rx.state==ZAPP_RX_FAULT);
 zboard_init(&b,&bo);assert(zboard_start(&b));zruntime_init(&r);
 m.inhibited=0;assert(zruntime_step(&r,&b,&ro,&po,&a)==-1&&a.rx.state==ZAPP_RX_FAULT&&r.fault);
 c=(capture){0};zapp_draw(&a,&canvas);assert(c.fault&&!c.live);
 puts("VFO A/B, exact frequency rendering, memory rejection, no stale RSSI, audio preferences, PTT, timer expiry/rollback and fault integration PASS");return 0;
}
