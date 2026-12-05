#include "zscan.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static uint8_t blob[102400];
typedef struct {unsigned reads,tunes,samples;int inhibited,muted,open,allow;uint32_t hz;zrx_mode mode;} mock;
static int rd(void*p,uint32_t off,void*out,size_t n){mock*m=p;assert(off+n<=sizeof blob&&n<=48);m->reads++;memcpy(out,blob+off,n);return 1;}
static void record(unsigned ch,uint32_t hz,unsigned mode,unsigned scan){
 uint8_t*p=blob+ch*48;p[0]=hz>>24;p[1]=hz>>16;p[2]=hz>>8;p[3]=hz;p[37]=(uint8_t)mode;memcpy(p+8,"TEST",5);
 blob[0xd000+ch/8]|=(uint8_t)(1u<<(ch%8));
 unsigned shift=2*(ch%4);blob[0xd080+ch/4]=(uint8_t)((blob[0xd080+ch/4]&~(3u<<shift))|(scan<<shift));
}
static int ok(void*p){(void)p;return 1;}
static int inhibit(void*p){((mock*)p)->inhibited=1;return 1;}
static int verify(void*p){return ((mock*)p)->inhibited;}
static int mute(void*p,uint8_t v){mock*m=p;assert(v);m->muted=v;return 1;}
static int stop(void*p){((mock*)p)->muted=1;return 1;}
static int supports(void*p,const zrx_request*q){(void)q;return ((mock*)p)->allow;}
static int tune(void*p,const zrx_request*q){mock*m=p;assert(m->muted);m->tunes++;m->hz=q->hz;m->mode=q->mode;return 1;}
static int volume(void*p,uint8_t v){(void)p;assert(!v);return 1;}
static int sample(void*p,zrx_sample*s){mock*m=p;m->samples++;*s=(zrx_sample){-95,(uint8_t)m->open};return 1;}
int main(void){
 mock m={0};m.muted=1;m.allow=1;
 memset(blob,255,sizeof blob);memset(blob+0xd000,0,125);memcpy(blob+0x16b00,"EDG1\x02",5);
 record(0,145500000,1,1);record(1,120000000,2,0);record(999,433500000,0,2);
 blob[0x10000]=3;blob[0x10001]=231;blob[0x14000+999*4]=254;
 ztyt_stream f;assert(ztyt_stream_open(&f,rd,&m));zfactory_page page={0};
 assert(zfactory_page_read(&f,0,0,0,&page)==1&&page.present[0]&&page.present[1]&&!page.present[2]&&page.rows[1].rx.mode==ZRX_AM);
 assert(zfactory_page_read(&f,0,0,992,&page)==1&&page.present[7]&&page.rows[7].channel==999);
 assert(zfactory_page_read(&f,1,0,0,&page)==1&&page.present[0]&&page.rows[0].channel==999);
 blob[0x14000+999*4]=255;
 assert(zfactory_page_read(&f,1,0,0,&page)==-1&&page.rows[0].channel==999);
 zboard b;zboard_ops bo={&m,inhibit,verify,ok,ok,ok,stop,ok};zboard_init(&b,&bo);assert(zboard_start(&b));
 zrx_ops ro={&m,supports,mute,tune,volume,sample};zscan s;zscan_init(&s);
 assert(!zscan_begin_range(&s,145500000,145525000,0,ZRX_FM));
 assert(zscan_begin_range(&s,145500000,145525000,12500,ZRX_NFM));
 assert(!zscan_step(&s,&b,&ro,0)&&m.tunes==1&&!m.samples);
 assert(!zscan_step(&s,&b,&ro,99)&&!m.samples);
 assert(!zscan_step(&s,&b,&ro,100)&&m.samples==1);
 assert(!zscan_step(&s,&b,&ro,101)&&m.hz==145512500);
 m.open=1;assert(zscan_step(&s,&b,&ro,201)==1&&s.state==ZSCAN_HIT&&m.muted);
 assert(zscan_resume(&s,&b,&ro)==1);
 assert(!zscan_step(&s,&b,&ro,202)&&m.hz==145525000);
 m.open=0;assert(!zscan_step(&s,&b,&ro,302));
 assert(!zscan_step(&s,&b,&ro,303)&&m.hz==145500000);
 assert(zscan_stop(&s,&b,&ro)==1&&m.muted);
 assert(zscan_begin_factory(&s,&f));
 assert(!zscan_step(&s,&b,&ro,400)&&m.hz==120000000&&m.mode==ZRX_AM);
 assert(!zscan_step(&s,&b,&ro,500));
 unsigned before=m.reads;
 assert(!zscan_step(&s,&b,&ro,501)&&m.reads-before==8);
 assert(zscan_step(&s,&b,&ro,1002)==-1&&s.state==ZSCAN_FAULT&&m.muted);
 puts("1000-slot paging, group bitmap checks, FM/NFM/AM metadata, scan dwell/wrap/skip, hit/resume, bounded reads, timer expiry PASS");
 return 0;
}
