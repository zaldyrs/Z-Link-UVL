#include "ztyt_stream.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint8_t blob[ZTYT_CODEPLUG_BYTES];
static unsigned calls,maxread,failat;
static int read_fixture(void*ctx,uint32_t off,void*out,size_t n){
 assert(ctx==blob);assert(off+n<=sizeof blob);calls++;
 if(n>maxread)maxread=(unsigned)n;
 if(failat==calls)return 0;
 memcpy(out,blob+off,n);return 1;
}
static void fixture(unsigned layout){
 memset(blob,255,sizeof blob);memset(blob+0xd000,0,125);
 memcpy(blob+(layout==1?0x13b00:0x16b00),layout==1?"EDG1\x01":"EDG1\x02",5);
 calls=maxread=failat=0;
}
int main(void){
 ztyt_stream s;uint8_t record[48],scan;uint16_t ch;uint32_t mask;char name[25];
 for(unsigned l=1;l<=2;l++){
 fixture(l);unsigned last=l==1?15:31;
 assert(ztyt_stream_open(&s,read_fixture,blob));
 assert(ztyt_stream_groups(&s)==last+1);
 assert(ztyt_stream_channel(&s,999,record,&scan)==ZTYT_EMPTY);
 blob[0xd07c]=0x80;blob[0xd179]=0x80;blob[48*999]=0x12;
 /* correct scan flag byte is 0xd080+999/4 */
 blob[0xd080+999/4]=0x80;
 assert(ztyt_stream_channel(&s,999,record,&scan)==ZTYT_OK);
 assert(record[0]==0x12&&scan==2);
 assert(ztyt_stream_channel(&s,1000,record,&scan)==ZTYT_ERROR);
 unsigned p=(l==1?0x11000:0x12000)+last*256+254;
 blob[p]=l==1?0xe7:3;blob[p+1]=l==1?3:0xe7;
 assert(ztyt_stream_member(&s,1,last,127,&ch)==ZTYT_OK&&ch==999);
 assert(ztyt_stream_member(&s,1,last,0,&ch)==ZTYT_EMPTY);
 assert(ztyt_stream_member(&s,1,last+1,0,&ch)==ZTYT_ERROR);
 blob[p]=0x80;blob[p+1]=0x80;
 assert(ztyt_stream_member(&s,1,last,127,&ch)==ZTYT_ERROR&&ch==0xffff);
 unsigned b=(l==1?0x12800:0x15000)+999*(l==1?2:4)+last/8;
 blob[b]=0x7f;
 assert(ztyt_stream_mask(&s,1,999,&mask)==ZTYT_OK&&mask==(UINT32_C(1)<<last));
 unsigned nm=(l==1?0x13400:0x16500)+last*24;
 assert(ztyt_stream_name(&s,1,last,name)==ZTYT_EMPTY);
 memcpy(blob+nm,"TEST",5);
 assert(ztyt_stream_name(&s,1,last,name)==ZTYT_OK&&!strcmp(name,"TEST"));
 failat=calls+2;
 memset(record,1,48);scan=7;
 assert(ztyt_stream_channel(&s,999,record,&scan)==ZTYT_ERROR&&record[0]==0&&scan==0);
 assert(maxread==48);
 printf("layout %u: %u groups, max read %u bytes, boundary/error tests PASS\n",l,last+1,maxread);
 }
 fixture(2);memcpy(blob+0x13b00,"EDG1\x01",5);
 assert(!ztyt_stream_open(&s,read_fixture,blob)&&!ztyt_stream_groups(&s));
 fixture(2);failat=2;assert(!ztyt_stream_open(&s,read_fixture,blob));
 memset(blob,255,sizeof blob);failat=0;assert(!ztyt_stream_open(&s,read_fixture,blob));
 puts("unknown/conflicting markers and read failure PASS");
 return 0;
}
