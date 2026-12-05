#include "zsat_navigation.h"
#include <limits.h>
extern int zsat_validate(const uint8_t *,size_t,uint64_t);
#define HDR 56u
#define REC 32u
#define PT 16u
static uint16_t u16(const uint8_t*p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
static uint32_t u32(const uint8_t*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t u64(const uint8_t*p){return (uint64_t)u32(p)|((uint64_t)u32(p+4)<<32);}
static int64_t s32(const uint8_t*p){uint32_t n=u32(p);return n>INT32_MAX?(int64_t)n-4294967296LL:n;}
static int32_t s16(const uint8_t*p){uint16_t n=u16(p);return n>INT16_MAX?(int32_t)n-65536:n;}
int zsat_nav_open(zsat_nav*n,const uint8_t*d,size_t size,uint64_t now){
 if(!n)return 0;
 *n=(zsat_nav){0};
 if(!zsat_validate(d,size,now))return 0;
 n->data=d;n->size=size;n->valid_until=u64(d+24);n->count=u32(d+48);return 1;
}
static const uint8_t* find(const zsat_nav*n,uint32_t index,uint64_t now){
 if(!n||!n->data||n->size<HDR||index>=n->count||now<u64(n->data+8)||now>=n->valid_until)return 0;
 size_t at=HDR;
 for(uint32_t i=0;i<=index;i++){
  if(n->size-at<REC)return 0;
  const uint8_t*r=n->data+at;
  uint32_t count=u32(r+28);at+=REC;
  if(count<2||count>(n->size-at)/PT)return 0;
  if(i==index)return r;
  at+=(size_t)count*PT;
 }
 return 0;
}
int zsat_nav_pass(const zsat_nav*n,uint32_t index,uint64_t now,zsat_pass*out){
 if(!out)return 0;
 *out=(zsat_pass){0};
 const uint8_t*r=find(n,index,now);if(!r)return 0;
 *out=(zsat_pass){u32(r),u32(r+4),u64(r+8),u64(r+16),u16(r+24),u16(r+26)};
 return 1;
}
/* integer linear interpolation, no floating point required; ties truncate toward zero */
static int64_t lerp(int64_t a,int64_t b,uint32_t dt,uint32_t span){
 return a+(b-a)*(int64_t)dt/span;
}
int zsat_nav_position(const zsat_nav*n,uint32_t index,uint64_t now,zsat_position*out){
 if(!out)return 0;
 *out=(zsat_position){0};
 const uint8_t*r=find(n,index,now);if(!r)return 0;
 uint64_t start=u64(r+8),end=u64(r+16);
 if(now<start||now>end||now-start>UINT32_MAX)return 0;
 uint32_t t=(uint32_t)(now-start),count=u32(r+28);
 const uint8_t*pts=r+REC;
 uint32_t lo=0,hi=count-1;
 while(hi-lo>1){uint32_t mid=lo+(hi-lo)/2;if(u32(pts+(size_t)mid*PT)<=t)lo=mid;else hi=mid;}
 const uint8_t*a=pts+(size_t)lo*PT,*b=pts+(size_t)hi*PT;
 uint32_t oa=u32(a),ob=u32(b);if(ob<=oa||t<oa||t>ob)return 0;
 uint32_t dt=t-oa,span=ob-oa;
 int32_t az0=u16(a+4),az1=u16(b+4),delta=az1-az0;
 if(delta>18000)delta-=36000;
 if(delta< -18000)delta+=36000;
 int64_t az=lerp(az0,az0+delta,dt,span);
 int64_t dop=lerp(s32(a+12),s32(b+12),dt,span);
 int64_t rx=(int64_t)u32(r+4)+dop;
 if(rx<0||rx>UINT32_MAX)return 0;
 out->az_cdeg=(uint16_t)((az+36000)%36000);
 out->el_cdeg=(int16_t)lerp(s16(a+6),s16(b+6),dt,span);
 out->range_rate_m_s=(int32_t)lerp(s32(a+8),s32(b+8),dt,span);
 out->doppler_hz=(int32_t)dop;out->corrected_rx_hz=(uint32_t)rx;
 return 1;
}
