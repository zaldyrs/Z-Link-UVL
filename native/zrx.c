#include "zrx.h"
void zrx_init(zrx*r){if(r){*r=(zrx){0};r->muted=1;r->user_muted=1;}}
static void invalidate(zrx*r){r->valid=0;r->last=(zrx_sample){0};}
static int fault(zrx*r,zboard*b){
 r->fault=1;r->configured=0;invalidate(r);
 /* Do not report a confirmed muted state after failed hardware I/O. */
 if(b)zboard_stop(b);
 return -1;
}
static int ready(zrx*r,zboard*b,const zrx_ops*o){
 if(!r||!b||r->fault)return -1;
 if(b->state!=ZBOARD_READY)return fault(r,b);
 if(!o||!o->supports||!o->mute||!o->tune_muted||!o->volume||!o->sample)return fault(r,b);
 return zboard_poll(b)?1:fault(r,b);
}
static int check(zrx*r,zboard*b,int result){
 return result==1&&zboard_poll(b)?1:fault(r,b);
}
static int mute(zrx*r,zboard*b,const zrx_ops*o,uint8_t value){
 if(check(r,b,o->mute(o->ctx,value))!=1)return -1;
 r->muted=value;return 1;
}
int zrx_tune(zrx*r,zboard*b,const zrx_ops*o,zrx_request q){
 if(ready(r,b,o)!=1)return -1;
 /* Metadata bounds from factory reference, NOT verified RF coverage. */
 if(q.hz<108000000u||q.hz>660000000u||(unsigned)q.mode>ZRX_NAM)return 0;
 int supported=o->supports(o->ctx,&q);
 if(!zboard_poll(b))return fault(r,b);
 if(supported==0)return 0;
 if(supported!=1)return fault(r,b);
 invalidate(r);r->configured=0;
 if(mute(r,b,o,1)!=1)return -1;
 if(check(r,b,o->tune_muted(o->ctx,&q))!=1)return -1;
 /* Set known session volume after tune; never assume adapter retained it. */
 if(check(r,b,o->volume(o->ctx,r->volume))!=1)return -1;
 r->tuned=q;r->configured=1;return 1;
}
int zrx_volume(zrx*r,zboard*b,const zrx_ops*o,unsigned value){
 if(ready(r,b,o)!=1)return -1;
 if(value>100)return 0;
 if(!r->configured)return 0;
 invalidate(r);
 if(mute(r,b,o,1)!=1)return -1;
 if(check(r,b,o->volume(o->ctx,(uint8_t)value))!=1)return -1;
 r->volume=(uint8_t)value;return 1;
}
int zrx_user_mute(zrx*r,zboard*b,const zrx_ops*o,unsigned value){
 if(ready(r,b,o)!=1)return -1;
 if(value>1)return 0;
 r->user_muted=(uint8_t)value;
 /* User unmute is a request; fresh status must precede actual unmute. */
 invalidate(r);
 if(mute(r,b,o,1)!=1)return -1;
 return 1;
}
int zrx_suspend(zrx*r,zboard*b,const zrx_ops*o){
 if(ready(r,b,o)!=1)return -1;
 invalidate(r);
 if(!r->muted&&mute(r,b,o,1)!=1)return -1;
 r->configured=0;r->tuned=(zrx_request){0};return 1;
}
int zrx_poll(zrx*r,zboard*b,const zrx_ops*o){
 if(ready(r,b,o)!=1)return -1;
 if(!r->configured)return 0;
 zrx_sample s={32767,255};int result=o->sample(o->ctx,&s);
 if(!zboard_poll(b))return fault(r,b);
 if(result==0){invalidate(r);return mute(r,b,o,1)==1?0:-1;}
 if(result!=1||s.rssi_dbm<-160||s.rssi_dbm>20||s.squelch_open>1)return fault(r,b);
 uint8_t wanted=(uint8_t)(r->user_muted||!r->volume||!s.squelch_open);
 if(wanted!=r->muted&&mute(r,b,o,wanted)!=1)return -1;
 r->last=s;r->valid=1;return 1;
}
