#include "zbk_status.h"
#include <assert.h>
#include <stdio.h>
typedef struct {unsigned selected,edge,cmd,reads;uint8_t bit,inhibited,sq;int sq_result,allow;uint16_t id,rssi;} mock;
static int ok(void*p){(void)p;return 1;}
static int inhibit(void*p){((mock*)p)->inhibited=1;return 1;}
static int verify(void*p){return ((mock*)p)->inhibited;}
static int select_bus(void*p,uint8_t v){mock*m=p;m->selected=v;if(v){m->edge=0;m->cmd=0;m->reads++;}return 1;}
static int clock_bus(void*p,uint8_t v){mock*m=p;if(v&&m->selected){if(m->edge<8)m->cmd=(m->cmd<<1)|m->bit;m->edge++;}return 1;}
static int output(void*p,uint8_t v){((mock*)p)->bit=v;return 1;}
static int sample(void*p,uint8_t*v){mock*m=p;assert(m->edge>=9&&m->edge<=24);unsigned a=m->cmd&127;uint16_t w=a==3?m->id:m->rssi;*v=(uint8_t)((w>>(24-m->edge))&1);return 1;}
static int delay(void*p,unsigned n){(void)p;(void)n;return 1;}
static int allow(void*p,uint8_t a){mock*m=p;return m->allow&&(a==3||a==0x67);}
static int sq(void*p,uint8_t*v){mock*m=p;*v=m->sq;return m->sq_result;}
static void setup(mock*m,zboard*b,zbk4829_bus*bus){
 *m=(mock){0};m->id=0x4829;m->rssi=134;m->sq=1;m->sq_result=1;m->allow=1;
 zboard_ops o={m,inhibit,verify,ok,ok,ok,ok,ok};zboard_init(b,&o);assert(zboard_start(b));zbk4829_init(bus);
}
int main(void){
 /* ALL register addresses and expected ID here are synthetic fixture values. */
 zbk_profile p={3,0x67,0,1,0xffff,0x4829,0x1ff,-320,1,1,1};
 mock m;zboard b;zbk4829_bus bus;zbk_status s;zrx_sample out={-1,0};
 zbk4829_ops o={&m,select_bus,clock_bus,output,ok,sample,delay,allow};
 setup(&m,&b,&bus);p.board_verified=0;
 assert(zbk_status_open(&s,&p,&bus,&b,&o,&m,sq)==0&&!m.reads);p.board_verified=1;
 assert(zbk_status_open(&s,&p,&bus,&b,&o,&m,sq)==1&&m.reads==2);
 assert(zbk_status_sample(&s,&out)==1&&out.rssi_dbm==-93&&out.squelch_open==1);
 m.sq_result=0;out.rssi_dbm=-7;assert(zbk_status_sample(&s,&out)==0&&out.rssi_dbm==-7);
 m.sq_result=1;m.sq=2;assert(zbk_status_sample(&s,&out)==-1&&s.fault&&!s.active&&out.rssi_dbm==-7);
 setup(&m,&b,&bus);m.id=0xffff;assert(zbk_status_open(&s,&p,&bus,&b,&o,&m,sq)==-1&&s.fault);
 setup(&m,&b,&bus);m.id=0x1234;assert(zbk_status_open(&s,&p,&bus,&b,&o,&m,sq)==-1);
 setup(&m,&b,&bus);m.allow=0;assert(zbk_status_open(&s,&p,&bus,&b,&o,&m,sq)==-1&&!m.reads);
 int16_t db=0;
 for(unsigned i=0;i<=360;i++){assert(zbk_rssi_decode(&p,(uint16_t)i,&db)==1);assert(db==((int)i-320)/2);}
 assert(!zbk_rssi_decode(&p,361,&db));
 p.rssi_mask=0x155;assert(!zbk_rssi_decode(&p,134,&db));
 puts("361 calibrated decoder fixtures; identity mismatch, denied access, unavailable/invalid squelch, unverified profile rejection PASS");return 0;
}
