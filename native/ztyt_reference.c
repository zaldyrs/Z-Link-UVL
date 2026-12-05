#include "ztyt_reference.h"
#define USE 0xd000u
#define SCAN 0xd080u
#define SETTINGS 0xd400u
static uint32_t be32(const uint8_t*p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static int valid(const ztyt_view*v){return v&&v->bytes&&v->size==ZTYT_CODEPLUG_BYTES;}
int ztyt_open(ztyt_view*v,const uint8_t*b,size_t n){
 if(!v)return 0;
 *v=(ztyt_view){0};if(!b||n!=ZTYT_CODEPLUG_BYTES)return 0;
 v->bytes=b;v->size=n;return 1;
}
static int decode(const uint8_t*p,uint16_t slot,uint8_t scan,ztyt_channel*out){
 ztyt_channel c={0};
 c.slot=slot;c.scan=scan;c.rx_hz=be32(p);c.tx_hz=be32(p+4);c.offset_hz=be32(p+32);
 c.mode=p[37]&7;c.rx_only=(p[37]>>5)&1;c.tx_tone_type=p[38]>>5;c.tx_tone_index=p[40];c.rx_tone_type=p[39]&7;c.rx_tone_index=p[41];
 if(c.rx_hz<108000000u||c.rx_hz>660000000u||c.mode>3)return 0;
 for(unsigned i=0;i<24&&p[8+i];i++)c.name[i]=(char)p[8+i];
 *out=c;return 1;
}
int ztyt_memory(const ztyt_view*v,unsigned slot,ztyt_channel*out){
 if(!out)return 0;
 *out=(ztyt_channel){0};if(!valid(v)||slot<1||slot>ZTYT_MEMORY_COUNT)return 0;
 unsigned i=slot-1;
 if(!(v->bytes[USE+i/8]&(1u<<(i%8))))return 0;
 uint8_t scan=(v->bytes[SCAN+i/4]>>(2*(i%4)))&3;
 return decode(v->bytes+48*i,(uint16_t)slot,scan,out);
}
int ztyt_vfo(const ztyt_view*v,unsigned side,ztyt_channel*out){
 if(!out)return 0;
 *out=(ztyt_channel){0};if(!valid(v)||side>1)return 0;
 return decode(v->bytes+48000+48*side,(uint16_t)(1001+side),0,out);
}
int ztyt_prefs(const ztyt_view*v,ztyt_preferences*out){
 if(!out)return 0;
 *out=(ztyt_preferences){0};if(!valid(v))return 0;
 const uint8_t*p=v->bytes+SETTINGS;
 /* 3.09.21 backup has a shortcut index outside July's table.
  * Preserve raw indexes, never interpret an unknown one as an action. */
 if(p[0x30]>3||p[0x25]>1)return 0;
 *out=(ztyt_preferences){p[0x30],p[0x25],p[0x10],p[0x11],p[0x12],p[0x13],p[0x14],p[0x15]};return 1;
}
