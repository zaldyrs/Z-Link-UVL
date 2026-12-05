#include "zruntime.h"
void zruntime_init(zruntime*r){if(r){*r=(zruntime){0};zrx_init(&r->receiver);}}
static int fail(zruntime*r,zboard*b,zapp*a){
 if(r){r->fault=1;r->receiver.fault=1;r->receiver.configured=0;r->receiver.valid=0;}
 if(a){a->rx=(zapp_rx_view){0};a->rx.state=ZAPP_RX_FAULT;}
 if(b)zboard_stop(b);
 return -1;
}
static int ready(zruntime*r,zboard*b,zapp*a){
 if(!r||!b||!a||r->fault||r->receiver.fault||!zboard_poll(b))return fail(r,b,a);
 return 1;
}
static int same(zrx_request a,zrx_request b){return a.hz==b.hz&&a.mode==b.mode;}
static void show(zapp*a,const zrx*r,zrx_request q,unsigned state){
 a->rx=(zapp_rx_view){0};a->rx.state=(uint8_t)state;
 a->rx.hz=q.hz;a->rx.side=a->radio.active;a->rx.narrow=(uint8_t)(q.mode==ZRX_NFM);
 if(state==ZAPP_RX_LIVE){a->rx.rssi_dbm=r->last.rssi_dbm;a->rx.squelch_open=r->last.squelch_open;a->rx.muted=r->muted;a->rx.volume=r->volume;}
}
int zruntime_step(zruntime*r,zboard*b,const zrx_ops*o,const zpanel_ops*p,zapp*a){
 if(ready(r,b,a)!=1)return -1;
 a->rx=(zapp_rx_view){0};
 if(!p||!p->key)return fail(r,b,a);
 zui_key k=(zui_key)255;int key=p->key(p->ctx,&k);
 if(!zboard_poll(b)||key<0||key>1||(key==1&&(unsigned)k>ZKEY_PTT))return fail(r,b,a);
 if(key==1)zapp_key(a,k);
 zchannel c;zrx*rx=&r->receiver;
 if(!zradio_current(&a->radio,&a->channels,&c)){
  r->rejected_valid=0;
  if(zrx_suspend(rx,b,o)!=1)return fail(r,b,a);
  return 1;
 }
 zrx_request q={c.rx_hz,c.narrow?ZRX_NFM:ZRX_FM};
 if(r->rejected_valid&&same(q,r->rejected)){
  show(a,rx,q,ZAPP_RX_UNSUPPORTED);return 1;
 }
 r->rejected_valid=0;
 if(!rx->configured||!same(q,rx->tuned)){
  int result=zrx_tune(rx,b,o,q);
  if(result<0)return fail(r,b,a);
  if(!result){
   if(zrx_suspend(rx,b,o)!=1)return fail(r,b,a);
   r->rejected=q;r->rejected_valid=1;show(a,rx,q,ZAPP_RX_UNSUPPORTED);return 1;
  }
 }
 int result=zrx_poll(rx,b,o);
 if(result<0)return fail(r,b,a);
 show(a,rx,q,result?ZAPP_RX_LIVE:ZAPP_RX_WAIT);return 1;
}
int zruntime_volume(zruntime*r,zboard*b,const zrx_ops*o,zapp*a,unsigned v){
 if(ready(r,b,a)!=1)return -1;
 int result=zrx_volume(&r->receiver,b,o,v);
 if(result<0)return fail(r,b,a);
 if(result)a->rx=(zapp_rx_view){0};
 return result;
}
int zruntime_mute(zruntime*r,zboard*b,const zrx_ops*o,zapp*a,unsigned v){
 if(ready(r,b,a)!=1)return -1;
 int result=zrx_user_mute(&r->receiver,b,o,v);
 if(result<0)return fail(r,b,a);
 if(result)a->rx=(zapp_rx_view){0};
 return result;
}

int zruntime_expire(zruntime*r,zboard*b,const zrx_ops*o,zapp*a,uint64_t now){
 if(ready(r,b,a)!=1)return -1;
 if(!r->have_time)return 0;
 if(now<r->last_ms)return fail(r,b,a);
 if(now-r->last_ms<=UINT64_C(500))return 1;
 if(zrx_suspend(&r->receiver,b,o)!=1)return fail(r,b,a);
 a->rx=(zapp_rx_view){0};return 0;
}
int zruntime_step_at(zruntime*r,zboard*b,const zrx_ops*o,const zpanel_ops*p,zapp*a,uint64_t now){
 if(zruntime_expire(r,b,o,a,now)<0)return -1;
 int result=zruntime_step(r,b,o,p,a);
 if(result==1){r->last_ms=now;r->have_time=1;}
 return result;
}
