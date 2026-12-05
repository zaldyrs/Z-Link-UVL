#include "zscan.h"
#define DWELL_MS UINT64_C(100)
#define MAX_GAP_MS UINT64_C(500)
void zscan_init(zscan*s){if(s){*s=(zscan){0};zrx_init(&s->receiver);}}
int zscan_begin_range(zscan*s,uint32_t low,uint32_t high,uint32_t step,zrx_mode mode){
 if(!s||s->state!=ZSCAN_IDLE||low<108000000u||high>660000000u||low>high||!step||step>1000000u||(unsigned)mode>ZRX_NAM)return 0;
 s->kind=0;s->low=low;s->high=high;s->step=step;s->mode=(uint8_t)mode;s->current=(zrx_request){low,mode};s->state=ZSCAN_NEXT;s->have_time=0;return 1;
}
int zscan_begin_factory(zscan*s,const ztyt_stream*f){
 if(!s||s->state!=ZSCAN_IDLE||!ztyt_stream_groups(f))return 0;
 s->factory=f;s->kind=1;s->cursor=0;s->state=ZSCAN_NEXT;s->have_time=0;return 1;
}
static int fault(zscan*s,zboard*b){
 if(s){s->state=ZSCAN_FAULT;s->receiver.fault=1;s->receiver.valid=0;s->receiver.configured=0;}
 if(b)zboard_stop(b);
 return -1;
}
static int ready(zscan*s,zboard*b,const zrx_ops*o){
 if(!s||!b||!o||s->state==ZSCAN_FAULT||!zboard_poll(b))return 0;
 return 1;
}
static void advance(zscan*s){
 if(!s->kind)s->current.hz=s->high-s->current.hz<s->step?s->low:s->current.hz+s->step;
 s->state=ZSCAN_NEXT;
}
int zscan_step(zscan*s,zboard*b,const zrx_ops*o,uint64_t now){
 if(!ready(s,b,o))return fault(s,b);
 if(s->state==ZSCAN_IDLE)return 0;
 if(s->have_time&&(now<s->last_ms||now-s->last_ms>MAX_GAP_MS))return fault(s,b);
 s->last_ms=now;s->have_time=1;
 if(s->state==ZSCAN_HIT){
  /* Refresh held signal, never unmute. Missing sample resumes scanning. */
  int r=zrx_poll(&s->receiver,b,o);
  if(r<0)return fault(s,b);
  if(r==1&&s->receiver.last.squelch_open)return 1;
  advance(s);return 0;
 }
 if(s->state==ZSCAN_DWELL){
  if(now-s->tuned_ms<DWELL_MS)return 0;
  int r=zrx_poll(&s->receiver,b,o);
  if(r<0)return fault(s,b);
  if(r==1&&s->receiver.last.squelch_open){s->state=ZSCAN_HIT;return 1;}
  advance(s);return 0;
 }
 if(s->kind){
  /* Bounded work: at most eight slots per call. Skip scan flags 1 and 3. */
  int found=0;
  for(unsigned i=0;i<8;i++){
   zfactory_channel c;unsigned ch=s->cursor;s->cursor=(uint16_t)((ch+1)%1000);
   int result=zfactory_read(s->factory,ch,&c);
   if(result<0)return fault(s,b);
   if(result==1&&(c.scan==0||c.scan==2)){s->current=c.rx;found=1;break;}
  }
  if(!found)return 0;
 }
 int r=zrx_tune(&s->receiver,b,o,s->current);
 if(r<0)return fault(s,b);
 if(!r){
  if(zrx_suspend(&s->receiver,b,o)!=1)return fault(s,b);
  advance(s);return 0;
 }
 s->tuned_ms=now;s->state=ZSCAN_DWELL;return 0;
}
int zscan_resume(zscan*s,zboard*b,const zrx_ops*o){
 if(!ready(s,b,o))return fault(s,b);
 if(s->state!=ZSCAN_HIT)return 0;
 if(zrx_suspend(&s->receiver,b,o)!=1)return fault(s,b);
 advance(s);return 1;
}
int zscan_stop(zscan*s,zboard*b,const zrx_ops*o){
 if(!ready(s,b,o))return fault(s,b);
 if(zrx_suspend(&s->receiver,b,o)!=1)return fault(s,b);
 zscan_init(s);return 1;
}
