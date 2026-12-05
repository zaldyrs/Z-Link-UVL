#include "zbk4829_bus.h"
#include <assert.h>
#include <stdio.h>
typedef struct {
 unsigned calls,fail_at,drop_at,edges,samples,cmd,elapsed,rise,fall,asserted;
 unsigned writes,selects;uint16_t word;
 uint8_t selected,clk,output,bit,inhibited,allow,invalid_sample;
} mock;
static int step(mock*m){
 ++m->calls;if(m->calls==m->drop_at)m->inhibited=0;
 return m->calls!=m->fail_at;
}
static int ok(void*p){(void)p;return 1;}
static int inhibit(void*p){((mock*)p)->inhibited=1;return 1;}
static int verify(void*p){return ((mock*)p)->inhibited;}
static int select_bus(void*p,uint8_t v){
 mock*m=p;if(!step(m))return 0;
 if(v){assert(!m->clk&&!m->selected&&!m->output);m->asserted=m->elapsed;m->selects++;}
 m->selected=v;return 1;
}
static int clock_bus(void*p,uint8_t v){
 mock*m=p;if(!step(m))return 0;
 if(m->selected&&v&&!m->clk){
  assert(m->elapsed-m->fall>=1);
  assert(m->elapsed-m->asserted>=2);
  m->rise=m->elapsed;m->edges++;
  if(m->edges<=8){assert(m->output);m->cmd=(m->cmd<<1)|m->bit;}
  else assert(!m->output);
 }
 if(m->selected&&!v&&m->clk){
  assert(m->elapsed-m->rise>=2);
  if(m->edges==8)assert(!m->output);
  m->fall=m->elapsed;
 }
 m->clk=v;return 1;
}
static int data_out(void*p,uint8_t v){
 mock*m=p;if(!step(m))return 0;
 assert(m->selected&&!m->clk&&m->edges<8&&v<=1);
 m->output=1;m->bit=v;m->writes++;return 1;
}
static int data_in(void*p){mock*m=p;if(!step(m))return 0;m->output=0;return 1;}
static int sample(void*p,uint8_t*v){
 mock*m=p;if(!step(m))return 0;
 assert(m->selected&&m->clk&&!m->output&&m->edges==9+m->samples&&m->samples<16);
 *v=m->invalid_sample?2:(uint8_t)((m->word>>(15-m->samples))&1u);
 m->samples++;return 1;
}
static int delay(void*p,unsigned n){mock*m=p;if(!step(m))return 0;assert(n>=2);m->elapsed+=n;return 1;}
static int allow(void*p,uint8_t address){mock*m=p;assert(address<128);return m->allow;}
static void reset(mock*m,zboard*b,zbk4829_bus*s){
 *m=(mock){0};m->allow=1;
 zboard_ops o={m,inhibit,verify,ok,ok,ok,ok,ok};zboard_init(b,&o);
 assert(zboard_start(b));zbk4829_init(s);
}
int main(void){
 mock m;zboard b;zbk4829_bus s;
 zbk4829_ops o={&m,select_bus,clock_bus,data_out,data_in,sample,delay,allow};
 uint16_t v=0;unsigned count=0;
 for(unsigned a=0;a<128;a++){
  reset(&m,&b,&s);m.word=(uint16_t)(0xa5c3u^a);
  assert(zbk4829_read(&s,&b,&o,a,&v)==1&&v==m.word);
  assert(m.edges==24&&m.writes==8&&m.samples==16&&m.cmd==(0x80u|a));
  assert(!m.selected&&!m.output&&!m.clk&&!s.fault);
  count=m.calls;
 }
 reset(&m,&b,&s);v=0x1234;m.allow=0;
 assert(zbk4829_read(&s,&b,&o,0,&v)==0&&v==0x1234&&!m.calls);
 assert(zbk4829_read(&s,&b,&o,128,&v)==0&&!m.calls);
 for(unsigned i=1;i<=count;i++){
  reset(&m,&b,&s);m.fail_at=i;v=0xbeef;
  assert(zbk4829_read(&s,&b,&o,17,&v)==-1&&v==0xbeef&&s.fault);
  assert(!m.selected&&!m.output&&!m.clk&&m.inhibited);
  assert(zbk4829_read(&s,&b,&o,17,&v)==-1);
 }
 reset(&m,&b,&s);m.invalid_sample=1;v=0x1234;
 assert(zbk4829_read(&s,&b,&o,0,&v)==-1&&v==0x1234);
 reset(&m,&b,&s);m.drop_at=20;v=0x1234;
 assert(zbk4829_read(&s,&b,&o,0,&v)==-1&&v==0x1234&&b.state==ZBOARD_FAULT);
 printf("128 address encodings; 24 clock edges/read; %u injected bus callback failures; turnaround, rejection, interlock and invalid sample PASS\n",count);
 return 0;
}
