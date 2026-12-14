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

void zpanel_diag_init(zpanel_diag*d){if(d)*d=(zpanel_diag){0};}
static int diag_fail(zpanel_diag*d,zboard*b){
 if(d)d->io_fault=1;
 if(b)zboard_stop(b);
 return 0;
}
static int diag_ready(zpanel_diag*d,zboard*b,const zpanel_ops*o){
 if(!d||!b||d->io_fault||b->state!=ZBOARD_DISPLAY_READY)return 0;
 if(b->rx_attempted||!o||!zboard_poll_stage(b))return diag_fail(d,b);
 return 1;
}
static void diag_draw(const zui_canvas*c,const zpanel_diag*d){
 static const uint16_t bars[]={0xf800,0x07e0,0x001f,0xffff,0x0000,0x8410};
 static const char* const names[]={"MENU","BACK","UP","DOWN","LEFT","RIGHT","SELECT","HOME","A/B","VFO/MR","PF1","PF2","PTT BLOCKED"};
 c->rect(c->ctx,0,0,240,320,0x0000);
 c->rect(c->ctx,0,0,240,2,0xffff);c->rect(c->ctx,0,318,240,2,0xffff);
 c->rect(c->ctx,0,0,2,320,0xffff);c->rect(c->ctx,238,0,2,320,0xffff);
 c->text(c->ctx,10,10,"Z-LINK RX ALPHA",0xffff,2);
 c->text(c->ctx,10,30,"DISPLAY ONLY - RF OFF",0xffff,1);
 for(unsigned i=0;i<6;i++)c->rect(c->ctx,12+(int)i*36,54,36,64,bars[i]);
 c->text(c->ctx,12,126,"R     G     B     W     K     GR",0xffff,1);
 c->rect(c->ctx,12,145,216,2,0xffff);
 c->text(c->ctx,12,158,"LAST KEY:",0xffff,2);
 c->text(c->ctx,12,184,d->have_key&&d->last_key<=ZKEY_PTT?names[d->last_key]:"NONE",0x07e0,2);
 c->text(c->ctx,12,216,"KEY EVENTS:",0xffff,1);
 char count[6];unsigned value=d->events;
 for(int i=4;i>=0;i--){count[i]=(char)('0'+value%10);value/=10;}count[5]=0;
 c->text(c->ctx,12,234,count,0xffff,2);
 c->text(c->ctx,12,274,"NO RF INITIALIZATION",0xffff,1);
 c->text(c->ctx,12,290,"DO NOT PRESS PTT",0xffff,1);
 /* Asymmetric corner marks provide orientation evidence. */
 c->rect(c->ctx,4,4,4,4,0xf800);c->rect(c->ctx,232,4,4,4,0x07e0);
 c->rect(c->ctx,4,308,4,4,0x001f);c->rect(c->ctx,232,308,4,4,0xffff);
}
int zpanel_diag_frame(zpanel_diag*d,zboard*b,const zpanel_ops*o,uint16_t*buf,size_t cap){
 if(!diag_ready(d,b,o))return 0;
 if(!o->strip||!buf||cap<ZFB_WIDTH*ROWS)return diag_fail(d,b);
 for(unsigned y=0;y<ZFB_HEIGHT;y+=ROWS){
  zfb f;
  if(!zfb_init(&f,buf,cap,y,ROWS))return diag_fail(d,b);
  zui_canvas c=zfb_canvas(&f);diag_draw(&c,d);
  if(!diag_ready(d,b,o))return diag_fail(d,b);
  if(o->strip(o->ctx,y,ROWS,buf,ZFB_WIDTH*ROWS)!=1)return diag_fail(d,b);
  if(!diag_ready(d,b,o))return diag_fail(d,b);
 }
 return 1;
}
int zpanel_diag_key(zpanel_diag*d,zboard*b,const zpanel_ops*o){
 if(!diag_ready(d,b,o))return 0;
 if(!o->key)return diag_fail(d,b);
 zui_key k=(zui_key)255;int result=o->key(o->ctx,&k);
 if(!diag_ready(d,b,o))return diag_fail(d,b);
 if(result==0)return 1;
 if(result!=1||(unsigned)k>(unsigned)ZKEY_PTT)return diag_fail(d,b);
 d->have_key=1;d->last_key=(uint8_t)k;
 if(d->events<UINT16_MAX)d->events++;
 /* PTT observed as a blocked input only, never considered an accepted key. */
 if(k!=ZKEY_PTT)d->keys_seen|=(uint16_t)(1u<<(unsigned)k);
 return 1;
}
