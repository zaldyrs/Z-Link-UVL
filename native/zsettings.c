#include "zsettings.h"
#include <string.h>
#define HDR 20u
#define META 8u
#define CH 28u
#define BASE (HDR+META+2u*CH)
static uint16_t u16(const uint8_t*p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
static uint32_t u32(const uint8_t*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static void w16(uint8_t*p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void w32(uint8_t*p,uint32_t v){w16(p,(uint16_t)v);w16(p+2,(uint16_t)(v>>16));}
static uint32_t crc(const uint8_t*p,size_t n){
 uint32_t c=0xffffffffu;while(n--){c^=*p++;for(unsigned i=0;i<8;i++)c=(c>>1)^((c&1u)?0xedb88320u:0u);}return c^0xffffffffu;
}
static void pack(uint8_t*p,const zchannel*c){
 w32(p,c->rx_hz);w32(p+4,c->tx_hz);w16(p+8,c->ctcss_tenths);p[10]=c->narrow;p[11]=c->skip;
 memset(p+12,0,16);for(unsigned i=0;i<15&&c->name[i];i++)p[12+i]=(uint8_t)c->name[i];
}
static int unpack(const uint8_t*p,zchannel*c,int empty_ok){
 *c=(zchannel){0};
 if(!u32(p)&&empty_ok){for(unsigned i=0;i<CH;i++)if(p[i])return 0;return 1;}
 c->rx_hz=u32(p);c->tx_hz=u32(p+4);c->ctcss_tenths=u16(p+8);c->narrow=p[10];c->skip=p[11];
 memcpy(c->name,p+12,16);return zchannel_valid(c);
}
static int valid_parts(const zchannel_db*d,const zradio_state*r,uint8_t daylight){
 if(!d||!r||daylight>1||r->active>1||d->count>ZCHANNEL_CAPACITY)return 0;
 unsigned count=0;
 for(unsigned i=0;i<ZCHANNEL_CAPACITY;i++){
  if(d->used[i]>1)return 0;
  if(d->used[i]){if(!zchannel_valid(&d->entries[i]))return 0;count++;}
 }
 if(count!=d->count)return 0;
 for(unsigned i=0;i<2;i++){
  if(r->mode[i]>1||r->memory[i]>=ZCHANNEL_CAPACITY)return 0;
  if(r->vfo[i].rx_hz&&!zchannel_valid(&r->vfo[i]))return 0;
  if(r->mode[i]&&!d->used[r->memory[i]])return 0;
 }
 return 1;
}
size_t zsettings_encode_parts(const zchannel_db*d,const zradio_state*r,uint8_t daylight,uint8_t*out,size_t cap){
 if(!out||!valid_parts(d,r,daylight))return 0;
 size_t n=BASE+30u*d->count;if(cap<n)return 0;
 memset(out,0,n);memcpy(out,"ZCFG",4);w16(out+4,1);w16(out+6,HDR);w32(out+8,(uint32_t)n);w16(out+12,d->count);
 uint8_t*p=out+HDR;p[0]=daylight;p[1]=r->active;p[2]=r->mode[0];p[3]=r->mode[1];
 w16(p+4,r->memory[0]);w16(p+6,r->memory[1]);
 for(unsigned i=0;i<2;i++)if(r->vfo[i].rx_hz)pack(p+META+i*CH,&r->vfo[i]);
 p=out+BASE;
 for(unsigned i=0;i<ZCHANNEL_CAPACITY;i++)if(d->used[i]){w16(p,(uint16_t)i);pack(p+2,&d->entries[i]);p+=30;}
 w32(out+16,crc(out+HDR,n-HDR));return n;
}
size_t zsettings_encode(const zsettings*s,uint8_t*out,size_t cap){
 return s?zsettings_encode_parts(&s->channels,&s->radio,s->daylight,out,cap):0;
}
int zsettings_stage(zsettings*scratch,const uint8_t*b,size_t n){
 if(!scratch||!b||n<BASE||n>ZSETTINGS_MAX_BYTES||memcmp(b,"ZCFG",4)||u16(b+4)!=1||u16(b+6)!=HDR||u32(b+8)!=n||u16(b+14))return 0;
 unsigned count=u16(b+12);
 if(count>ZCHANNEL_CAPACITY||n!=BASE+30u*count||crc(b+HDR,n-HDR)!=u32(b+16))return 0;
 memset(scratch,0,sizeof(*scratch));
 const uint8_t*p=b+HDR;scratch->daylight=p[0];scratch->radio.active=p[1];scratch->radio.mode[0]=p[2];scratch->radio.mode[1]=p[3];
 scratch->radio.memory[0]=u16(p+4);scratch->radio.memory[1]=u16(p+6);
 for(unsigned i=0;i<2;i++)if(!unpack(p+META+i*CH,&scratch->radio.vfo[i],1))return 0;
 p=b+BASE;
 for(unsigned j=0;j<count;j++,p+=30){
  unsigned slot=u16(p);zchannel c;
  if(slot>=ZCHANNEL_CAPACITY||scratch->channels.used[slot]||!unpack(p+2,&c,0)||!zchannel_save(&scratch->channels,slot,&c))return 0;
 }
 return valid_parts(&scratch->channels,&scratch->radio,scratch->daylight);
}
int zsettings_decode(zsettings*out,zsettings*scratch,const uint8_t*b,size_t n){
 if(!out||!scratch||out==scratch||!zsettings_stage(scratch,b,n))return 0;
 *out=*scratch;return 1;
}
