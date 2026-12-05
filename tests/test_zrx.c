#include "zrx.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {
 char trace[128];unsigned n,fail,drop;int inhibited,support,sample_result,muted;
 zrx_sample sample;zrx_request tuned;unsigned vol;
} mock;
static int op(mock*m,char c){
 assert(m->n+1<sizeof m->trace);m->trace[m->n++]=c;m->trace[m->n]=0;
 if(m->n==m->drop)m->inhibited=0;
 return m->n!=m->fail;
}
static int inhibit(void*p){((mock*)p)->inhibited=1;return 1;}
static int verify(void*p){return ((mock*)p)->inhibited;}
static int ok(void*p){(void)p;return 1;}
static int stop(void*p){((mock*)p)->muted=1;return 1;}
static int supports(void*p,const zrx_request*q){mock*m=p;assert(q);return op(m,'S')?m->support:-1;}
static int mute(void*p,uint8_t v){mock*m=p;if(!op(m,v?'M':'U'))return 0;m->muted=v;return 1;}
static int tune(void*p,const zrx_request*q){mock*m=p;assert(m->muted);if(!op(m,'T'))return 0;m->tuned=*q;return 1;}
static int volume(void*p,uint8_t v){mock*m=p;assert(m->muted);if(!op(m,'V'))return 0;m->vol=v;return 1;}
static int sample(void*p,zrx_sample*s){mock*m=p;if(!op(m,'R'))return -1;*s=m->sample;return m->sample_result;}
static void reset(zrx*r,zboard*b,mock*m){
 *m=(mock){0};m->muted=1;m->support=1;m->sample_result=1;m->sample=(zrx_sample){-92,1};
 zboard_ops o={m,inhibit,verify,ok,ok,ok,stop,ok};zboard_init(b,&o);
 assert(zboard_start(b));zrx_init(r);
}
int main(void){
 mock m;zrx r;zboard b;zrx_ops o={&m,supports,mute,tune,volume,sample};
 zrx_request q={145500000,ZRX_FM};
 reset(&r,&b,&m);
 assert(zrx_tune(&r,&b,&o,(zrx_request){1,ZRX_FM})==0&&!m.n);
 assert(zrx_tune(&r,&b,&o,(zrx_request){q.hz,(zrx_mode)4})==0&&!m.n);
 m.support=0;assert(zrx_tune(&r,&b,&o,q)==0&&!strcmp(m.trace,"S"));
 m.support=1;assert(zrx_tune(&r,&b,&o,q)==1&&!strcmp(m.trace,"SSMTV"));
 assert(r.configured&&r.muted&&!r.valid&&!r.volume);
 assert(zrx_volume(&r,&b,&o,101)==0);
 assert(zrx_volume(&r,&b,&o,40)==1&&m.vol==40);
 assert(zrx_user_mute(&r,&b,&o,0)==1&&m.muted);
 assert(zrx_poll(&r,&b,&o)==1&&r.valid&&!m.muted&&r.last.rssi_dbm==-92);
 m.sample.squelch_open=0;assert(zrx_poll(&r,&b,&o)==1&&m.muted);
 m.sample.squelch_open=1;assert(zrx_poll(&r,&b,&o)==1&&!m.muted);
 m.sample_result=0;assert(zrx_poll(&r,&b,&o)==0&&!r.valid&&m.muted);
 m.sample_result=1;assert(zrx_poll(&r,&b,&o)==1&&!m.muted);
 assert(zrx_volume(&r,&b,&o,0)==1&&m.muted);
 assert(zrx_poll(&r,&b,&o)==1&&m.muted);
 assert(zrx_volume(&r,&b,&o,70)==1);
 assert(zrx_poll(&r,&b,&o)==1&&!m.muted);
 assert(zrx_user_mute(&r,&b,&o,1)==1&&m.muted);
 assert(zrx_poll(&r,&b,&o)==1&&m.muted);
 for(unsigned mode=0;mode<=3;mode++){
  assert(zrx_tune(&r,&b,&o,(zrx_request){433500000,(zrx_mode)mode})==1);
  assert(m.tuned.mode==(zrx_mode)mode&&r.muted&&!r.valid&&m.vol==70);
 }
 for(unsigned i=1;i<=4;i++){
  reset(&r,&b,&m);m.fail=i;
  assert(zrx_tune(&r,&b,&o,q)==-1&&r.fault&&!r.configured&&m.muted);
  assert(zrx_poll(&r,&b,&o)==-1);
 }
 for(unsigned i=1;i<=4;i++){
  reset(&r,&b,&m);m.drop=i;
  assert(zrx_tune(&r,&b,&o,q)==-1&&r.fault&&m.inhibited);
 }
 reset(&r,&b,&m);assert(zrx_tune(&r,&b,&o,q)==1);
 m.sample.rssi_dbm=99;assert(zrx_poll(&r,&b,&o)==-1&&r.fault&&!r.valid);
 reset(&r,&b,&m);assert(zrx_tune(&r,&b,&o,q)==1);
 m.sample_result=-1;assert(zrx_poll(&r,&b,&o)==-1&&r.fault);
 reset(&r,&b,&m);assert(zrx_tune(&r,&b,&o,q)==1);
 m.fail=m.n+2;assert(zrx_volume(&r,&b,&o,50)==-1&&r.fault);
 reset(&r,&b,&m);assert(zrx_tune(&r,&b,&o,q)==1);
 assert(zrx_volume(&r,&b,&o,50)==1);assert(zrx_user_mute(&r,&b,&o,0)==1);
 m.fail=m.n+2;assert(zrx_poll(&r,&b,&o)==-1&&r.fault&&m.muted);
 reset(&r,&b,&m);assert(zboard_stop(&b));assert(zrx_tune(&r,&b,&o,q)==-1);
 puts("4 modes; mute/tune/volume order; squelch/user mute/zero volume; unavailable status; 4 callback failures; 4 interlock losses; audio faults PASS");
 return 0;
}
