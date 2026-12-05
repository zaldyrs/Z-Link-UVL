#include "ztyt_stream.h"
#include <string.h>
static int rd(const ztyt_stream*s,uint32_t p,void*d,size_t n){
 return s&&s->read&&d&&p<=ZTYT_CODEPLUG_BYTES&&n<=ZTYT_CODEPLUG_BYTES-p&&s->read(s->ctx,p,d,n)==1;
}
int ztyt_stream_open(ztyt_stream*s,ztyt_read_fn fn,void*ctx){
 if(!s)return 0;
 *s=(ztyt_stream){0};if(!fn)return 0;
 ztyt_stream t={fn,ctx,0};uint8_t a[5],b[5];
 if(!rd(&t,0x13b00,a,5)||!rd(&t,0x16b00,b,5))return 0;
 int old=!memcmp(a,"EDG1\x01",5),modern=!memcmp(b,"EDG1\x02",5);
 if(old==modern)return 0;
 t.layout=old?1:2;*s=t;return 1;
}
unsigned ztyt_stream_groups(const ztyt_stream*s){
 if(!s||!s->read)return 0;
 return s->layout==1?16u:s->layout==2?32u:0u;
}
int ztyt_stream_channel(const ztyt_stream*s,unsigned ch,uint8_t record[48],uint8_t *scan){
 if(!record||!scan)return ZTYT_ERROR;
 memset(record,0,48);*scan=0;
 if(!ztyt_stream_groups(s)||ch>=1000)return ZTYT_ERROR;
 uint8_t used,flags,tmp[48];
 if(!rd(s,0xd000+ch/8,&used,1))return ZTYT_ERROR;
 if(!(used&(1u<<(ch%8))))return ZTYT_EMPTY;
 if(!rd(s,0xd080+ch/4,&flags,1)||!rd(s,48u*ch,tmp,48))return ZTYT_ERROR;
 memcpy(record,tmp,48);*scan=(flags>>(2*(ch%4)))&3;return ZTYT_OK;
}
int ztyt_stream_member(const ztyt_stream*s,unsigned kind,unsigned group,unsigned pos,uint16_t*channel){
 if(!channel)return ZTYT_ERROR;
 *channel=0xffff;
 if(kind>1||group>=ztyt_stream_groups(s)||pos>=128)return ZTYT_ERROR;
 uint32_t base=kind?(s->layout==1?0x11000:0x12000):0x10000;
 uint8_t x[2];if(!rd(s,base+256u*group+2u*pos,x,2))return ZTYT_ERROR;
 unsigned v=s->layout==1?((unsigned)x[1]<<8)|x[0]:((unsigned)x[0]<<8)|x[1];
 if(v==0xffff)return ZTYT_EMPTY;
 if(v>=1000)return ZTYT_ERROR;
 *channel=(uint16_t)v;return ZTYT_OK;
}
int ztyt_stream_mask(const ztyt_stream*s,unsigned kind,unsigned ch,uint32_t*membership){
 if(!membership)return ZTYT_ERROR;
 *membership=0;
 if(kind>1||ch>=1000||!ztyt_stream_groups(s))return ZTYT_ERROR;
 unsigned width=s->layout==1?2u:4u;
 uint32_t base=s->layout==1?(kind?0x12800:0x12000):(kind?0x15000:0x14000);
 uint8_t x[4];if(!rd(s,base+width*ch,x,width))return ZTYT_ERROR;
 uint32_t raw=0;for(unsigned i=0;i<width;i++)raw|=(uint32_t)x[i]<<(8*i);
 *membership=(~raw)&(width==2?UINT32_C(0xffff):UINT32_MAX);return ZTYT_OK;
}
int ztyt_stream_name(const ztyt_stream*s,unsigned kind,unsigned group,char name[25]){
 if(!name)return ZTYT_ERROR;
 memset(name,0,25);
 if(kind>1||group>=ztyt_stream_groups(s))return ZTYT_ERROR;
 uint32_t base=s->layout==1?(kind?0x13400:0x13000):(kind?0x16500:0x16000);
 uint8_t x[24];if(!rd(s,base+24u*group,x,24))return ZTYT_ERROR;
 if(x[0]==0xff||x[0]==0)return ZTYT_EMPTY;
 for(unsigned i=0;i<24&&x[i];i++)name[i]=(char)x[i];
 return ZTYT_OK;
}
