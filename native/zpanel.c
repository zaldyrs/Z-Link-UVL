#include "zpanel.h"
#include <string.h>
#define ROWS 16u
void zpanel_init(zpanel*p){if(p)*p=(zpanel){0};}
static int fail(zpanel*p,zboard*b){
 if(p){p->io_fault=1;p->rx_valid=0;p->rx=(zpanel_rx){0};}
 if(b)zboard_stop(b);
 return 0;
}
static int ready(zpanel*p,zboard*b,const zpanel_ops*o){
 if(!p||!b)return 0;
 if(p->io_fault||b->state!=ZBOARD_READY)return 0;
 if(!o)return fail(p,b);
 if(!zboard_poll(b))return fail(p,b);
 return 1;
}
int zpanel_frame(zpanel*p,zboard*b,const zpanel_ops*o,const zapp*a,uint16_t*buf,size_t cap){
 if(!ready(p,b,o))return 0;
 if(!o->strip||!a||!buf||cap<ZFB_WIDTH*ROWS)return fail(p,b);
 for(unsigned y=0;y<ZFB_HEIGHT;y+=ROWS){
  zfb f;
  /* Clear strip even if a particular UI screen does not paint every pixel. */
  memset(buf,0,ZFB_WIDTH*ROWS*sizeof(*buf));
  if(!zfb_init(&f,buf,cap,y,ROWS))return fail(p,b);
  zui_canvas c=zfb_canvas(&f);zapp_draw(a,&c);
  if(!zboard_poll(b))return fail(p,b);
  if(o->strip(o->ctx,y,ROWS,buf,ZFB_WIDTH*ROWS)!=1)return fail(p,b);
  if(!zboard_poll(b))return fail(p,b);
 }
 return 1;
}
int zpanel_step(zpanel*p,zboard*b,const zpanel_ops*o,zapp*a){
 if(!ready(p,b,o))return 0;
 if(!o->key||!o->rx_status||!a)return fail(p,b);
 zpanel_rx sample={32767,255,255};
 int result=o->rx_status(o->ctx,&sample);
 if(!zboard_poll(b))return fail(p,b);
 if(result==0){p->rx_valid=0;p->rx=(zpanel_rx){0};}
 else if(result==1&&sample.rssi_dbm>=-160&&sample.rssi_dbm<=20&&sample.squelch_open<=1&&sample.audio_muted<=1){
  p->rx=sample;p->rx_valid=1;
 }else return fail(p,b);
 zui_key k=(zui_key)255;
 result=o->key(o->ctx,&k);
 if(!zboard_poll(b))return fail(p,b);
 if(result==0)return 1;
 if(result!=1||(unsigned)k>(unsigned)ZKEY_PTT)return fail(p,b);
 /* PTT only goes to the app's RX-only notice. No TX callback exists. */
 zapp_key(a,k);return 1;
}
