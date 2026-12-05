#include "zsat_service.h"
#define HDR 32u
#define REC 32u
#define LIMIT 512u
static uint16_t u16(const uint8_t*p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
static uint32_t u32(const uint8_t*p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t u64(const uint8_t*p){return (uint64_t)u32(p)|((uint64_t)u32(p+4)<<32);}
static uint32_t crc32(const uint8_t*p,size_t n){
 uint32_t c=0xffffffffu;
 while(n--){c^=*p++;for(unsigned i=0;i<8;i++)c=(c>>1)^((c&1u)?0xedb88320u:0u);}
 return c^0xffffffffu;
}
static int band(uint32_t f){return (f>=136000000u&&f<=174000000u)||(f>=400000000u&&f<=470000000u);}
static int name_ok(const uint8_t*p){
 unsigned n=0;
 for(;n<16&&p[n];n++){
  unsigned c=p[n];
  if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='-'||c=='_'))return 0;
 }
 if(!n||n==16)return 0;
 for(;n<16;n++)if(p[n])return 0;
 return 1;
}
int zsat_service_open(zsat_service_db *db,const uint8_t*t,size_t nt,const uint8_t*s,size_t ns,uint64_t now){
 if(!db)return 0;
 *db=(zsat_service_db){0};
 if(!s||ns<HDR||s[0]!='Z'||s[1]!='S'||s[2]!='R'||s[3]!='V'||u16(s+4)!=1||u16(s+6)!=HDR)return 0;
 uint32_t count=u32(s+8);
 if(!count||count>LIMIT||ns!=HDR+(size_t)count*REC||nt>UINT32_MAX||nt!=u32(s+12))return 0;
 zsat_nav nav;
 if(!zsat_nav_open(&nav,t,nt,now)||nav.count!=count||nav.valid_until!=u64(s+24))return 0;
 if(crc32(t,nt)!=u32(s+16)||crc32(s+HDR,ns-HDR)!=u32(s+20))return 0;
 for(uint32_t i=0;i<count;i++){
  const uint8_t*r=s+HDR+(size_t)i*REC;
  zsat_pass p;
  uint16_t tone=u16(r+12);uint8_t mode=r[14];
  if(!zsat_nav_pass(&nav,i,now,&p)||p.norad!=u32(r)||p.reference_rx_hz!=u32(r+4)||p.end_utc>nav.valid_until)return 0;
  if(!band(u32(r+4))||!band(u32(r+8))||(mode!=1&&mode!=2)||r[15]||!name_ok(r+16))return 0;
  if(tone&&(mode==2||tone<670||tone>2541))return 0;
 }
 db->nav=nav;db->services=s;db->size=ns;return 1;
}
int zsat_service_get(const zsat_service_db*db,uint32_t i,uint64_t now,zsat_service*out){
 if(!out)return 0;
 *out=(zsat_service){0};
 zsat_pass p;
 if(!db||!db->services||!zsat_nav_pass(&db->nav,i,now,&p)||i>=LIMIT||db->size<HDR+((size_t)i+1)*REC)return 0;
 const uint8_t*r=db->services+HDR+(size_t)i*REC;
 out->norad=u32(r);out->rx_hz=u32(r+4);out->tx_hz=u32(r+8);out->ctcss_tenths=u16(r+12);out->mode=r[14];
 for(unsigned j=0;j<16;j++)out->id[j]=(char)r[16+j];
 return 1;
}
