#include "zsync.h"
#include <string.h>
static uint16_t u16(const uint8_t*p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
static uint32_t u32(const uint8_t*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
uint32_t zsync_crc32(const uint8_t*p,size_t n){
 uint32_t c=0xffffffffu;
 while(n--){c^=*p++;for(unsigned j=0;j<8;j++)c=(c>>1)^((c&1u)?0xedb88320u:0u);}
 return c^0xffffffffu;
}
void zsync_init(zsync_rx*r,uint8_t*b,size_t cap){if(r){*r=(zsync_rx){0};r->buffer=b;r->capacity=cap;}}
void zsync_abort(zsync_rx*r){
 if(!r)return;
 if(r->buffer&&r->received<=r->capacity)memset(r->buffer,0,r->received);
 uint8_t*b=r->buffer;size_t cap=r->capacity;zsync_init(r,b,cap);
}
int zsync_begin(zsync_rx*r,int allowed,uint8_t kind,uint32_t id,size_t total,uint32_t crc){
 if(!r||!allowed||!r->buffer||r->active||r->complete||kind<1||kind>3||!id||!total||total>r->capacity||total>UINT32_MAX)return 0;
 r->kind=kind;r->id=id;r->total=total;r->expected_crc=crc;r->received=0;r->active=1;return 1;
}
/* ZSYN, LE session ID, LE offset, LE payload length, reserved 0, LE chunk CRC, payload. */
int zsync_frame(zsync_rx*r,const uint8_t*f,size_t n){
 if(!r||!r->active||!f||n<20||n>ZSYNC_MAX_FRAME||memcmp(f,"ZSYN",4))return 0;
 unsigned len=u16(f+12);
 if(u32(f+4)!=r->id||u32(f+8)!=r->received||!len||len>ZSYNC_MAX_PAYLOAD||u16(f+14)||n!=20u+len||r->received>r->total||len>r->total-r->received||zsync_crc32(f+20,len)!=u32(f+16))return 0;
 memcpy(r->buffer+r->received,f+20,len);r->received+=len;return 1;
}
int zsync_finish(zsync_rx*r,uint32_t id){
 if(!r||!r->active||id!=r->id||r->received!=r->total)return 0;
 if(zsync_crc32(r->buffer,r->total)!=r->expected_crc){zsync_abort(r);return 0;}
 r->active=0;r->complete=1;return 1;
}
