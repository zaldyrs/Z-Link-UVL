#include "ztyt_reference.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint8_t raw[ZTYT_CODEPLUG_BYTES];
static void be32(uint8_t*p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(24-i*8));}
static void record(unsigned offset,unsigned mode){
 uint8_t*p=raw+offset;
 be32(p,145500000);be32(p+4,145500000);memcpy(p+8,"TEST",4);
 p[37]=(uint8_t)(mode|32);p[38]=32;p[40]=7;
}
int main(int argc,char**argv){
 ztyt_view v;ztyt_channel c;ztyt_preferences p;
 if(argc==2){
  FILE*f=fopen(argv[1],"rb");if(!f)return 2;
  size_t n=fread(raw,1,sizeof(raw),f);fclose(f);
  if(!ztyt_open(&v,raw,n))return 2;
  unsigned count=0,modes[4]={0},bitmap=0;
  for(unsigned i=1;i<=1000;i++){
   bitmap+=(raw[0xd000+(i-1)/8]>>((i-1)%8))&1;
   if(ztyt_memory(&v,i,&c)){count++;modes[c.mode]++;}
  }
  printf("bitmap=%u decoded=%u FM=%u FM-N=%u AM=%u AM-N=%u\n",bitmap,count,modes[0],modes[1],modes[2],modes[3]);
  return count==bitmap?0:1;
 }
 record(0,0);record(999*48,3);record(48000,1);record(48048,2);
 raw[0xd000]=1;raw[0xd000+124]=128;raw[0xd080+249]=128;
 raw[0xd430]=2;raw[0xd425]=1;raw[0xd412]=42;
 assert(!ztyt_open(&v,raw,102399));assert(ztyt_open(&v,raw,sizeof(raw)));
 assert(ztyt_memory(&v,1,&c)&&c.rx_hz==145500000&&c.mode==0&&c.rx_only&&c.tx_tone_index==7&&!strcmp(c.name,"TEST"));
 assert(ztyt_memory(&v,1000,&c)&&c.mode==3&&c.scan==2&&c.slot==1000);
 assert(!ztyt_memory(&v,2,&c)&&!ztyt_memory(&v,0,&c)&&!ztyt_memory(&v,1001,&c));
 assert(ztyt_vfo(&v,0,&c)&&c.mode==1&&c.slot==1001);
 assert(ztyt_vfo(&v,1,&c)&&c.mode==2&&c.slot==1002);
 assert(ztyt_prefs(&v,&p)&&p.rx_mode==2&&p.theme==1&&p.side2_short==42);
 raw[37]=7;assert(!ztyt_memory(&v,1,&c));
 puts("Factory reference fixtures PASS");return 0;
}
