#include "zbk4829_bus.h"
void zbk4829_init(zbk4829_bus*b){if(b)*b=(zbk4829_bus){0};}
static int complete(const zbk4829_ops*o){
 return o&&o->select&&o->clock&&o->data_output&&o->data_input&&o->sample&&o->delay_us&&o->allow_read;
}
static int fail(zbk4829_bus*s,zboard*b,const zbk4829_ops*o,int touched){
 s->fault=1;
 if(touched&&o){
  /* Best-effort deassert, release and idle. Never drive SDATA on fault. */
  if(o->select(o->ctx,0)!=1)s->cleanup_failed=1;
  if(o->data_input(o->ctx)!=1)s->cleanup_failed=1;
  if(o->clock(o->ctx,0)!=1)s->cleanup_failed=1;
 }
 if(b&&!zboard_stop(b))s->cleanup_failed=1;
 return -1;
}
#define STEP(x) do {if((x)!=1)goto bad;}while(0)
int zbk4829_read(zbk4829_bus*s,zboard*b,const zbk4829_ops*o,unsigned address,uint16_t*out){
 if(!s||!b||s->fault)return -1;
 if(!complete(o)||b->state!=ZBOARD_READY)return fail(s,b,o,0);
 if(!out||address>127)return 0;
 if(!zboard_poll(b))return fail(s,b,o,0);
 int permit=o->allow_read(o->ctx,(uint8_t)address);
 if(!zboard_poll(b))return fail(s,b,o,0);
 if(permit==0)return 0;
 if(permit!=1)return fail(s,b,o,0);
 void*c=o->ctx;uint8_t cmd=(uint8_t)(0x80u|address);
 uint16_t result=0;uint8_t bit;
 /* Conservative 2 us phases, <=250 kHz before callback overhead. */
 STEP(o->select(c,0));STEP(o->data_input(c));STEP(o->clock(c,0));STEP(o->delay_us(c,2));
 STEP(o->select(c,1));STEP(o->delay_us(c,2));
 for(unsigned i=0;i<8;i++){
  STEP(o->data_output(c,(uint8_t)((cmd>>(7-i))&1u)));
  STEP(o->delay_us(c,2));STEP(o->clock(c,1));STEP(o->delay_us(c,2));
  /* Release after A0 hold, before falling edge enables chip output. */
  if(i==7)STEP(o->data_input(c));
  STEP(o->clock(c,0));STEP(o->delay_us(c,2));
 }
 for(unsigned i=0;i<16;i++){
  STEP(o->clock(c,1));bit=255;STEP(o->sample(c,&bit));
  if(bit>1)goto bad;
  result=(uint16_t)((result<<1)|bit);
  STEP(o->delay_us(c,2));STEP(o->clock(c,0));STEP(o->delay_us(c,2));
 }
 STEP(o->select(c,0));STEP(o->delay_us(c,2));
 if(!zboard_poll(b))goto bad;
 *out=result;return 1;
bad:
 return fail(s,b,o,1);
}
#undef STEP
