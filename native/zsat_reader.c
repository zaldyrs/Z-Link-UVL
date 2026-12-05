/* Portable ZSAT v1 binary validator; no radio I/O, no dynamic allocation. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define HDR 56u
#define REC 32u
#define PT 16u
static uint16_t u16(const uint8_t *p){return (uint16_t)p[0]|((uint16_t)p[1]<<8);}
static uint32_t u32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static uint64_t u64(const uint8_t *p){return (uint64_t)u32(p)|((uint64_t)u32(p+4)<<32);}
static int64_t i32(const uint8_t *p){uint32_t n=u32(p); return n>0x7fffffffu?(int64_t)n-4294967296LL:n;}
static int32_t i16(const uint8_t *p){uint16_t n=u16(p); return n>32767?(int32_t)n-65536:n;}
static uint32_t crc32(const uint8_t *p,size_t n){
    uint32_t crc=0xffffffffu;
    while(n--){crc^=*p++;for(int i=0;i<8;i++) crc=(crc>>1)^((crc&1)?0xedb88320u:0u);}
    return crc^0xffffffffu;
}
/* Return 1 only for a valid, unexpired package. The caller supplies trusted UTC. */
int zsat_validate(const uint8_t *p,size_t size,uint64_t now){
    if(!p||size<HDR||memcmp(p,"ZSAT",4)||u16(p+4)!=1||u16(p+6)!=HDR)return 0;
    uint64_t generated=u64(p+8),end=u64(p+16),valid=u64(p+24);
    if(generated>=valid||valid>end||now<generated||now>=valid)return 0;
    if(i32(p+32)<-90000000||i32(p+32)>90000000||i32(p+36)<-180000000||i32(p+36)>180000000||u16(p+44)>9000||!u16(p+46))return 0;
    uint32_t count=u32(p+48);
    if(!count||count>(size-HDR)/REC||crc32(p+HDR,size-HDR)!=u32(p+52))return 0;
    size_t at=HDR;
    for(uint32_t i=0;i<count;i++){
        if(size-at<REC)return 0;
        const uint8_t *r=p+at;
        uint32_t norad=u32(r),ref=u32(r+4),n=u32(r+28);
        uint64_t a=u64(r+8),b=u64(r+16);
        if(!norad||a<generated||b>end||a>=b||u16(r+24)>9000||u16(r+26)>3||n<2)return 0;
        at+=REC;if(n>(size-at)/PT)return 0;
        uint32_t prev=0;
        for(uint32_t j=0;j<n;j++,at+=PT){
            const uint8_t *s=p+at;uint32_t off=u32(s);
            int64_t rate=i32(s+8),dop=i32(s+12);
            if((j==0&&off!=0)||(j&&off<=prev)||off>b-a||u16(s+4)>=36000||i16(s+6)<-9000||i16(s+6)>9000||rate<=-20000||rate>=20000)return 0;
            if(!ref&&dop)return 0;
            if(ref){int64_t residual=dop*299792458LL+(int64_t)ref*rate;if(residual>599584916LL||residual< -599584916LL)return 0;}
            prev=off;
        }
        if(prev!=b-a)return 0;
    }
    return at==size;
}
#ifdef ZSAT_CLI
int main(int argc,char **argv){
    if(argc!=2)return 2;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    if(fseek(f,0,SEEK_END)){fclose(f);return 2;}
    long n=ftell(f);if(n<0||n>16000000||fseek(f,0,SEEK_SET)){fclose(f);return 2;}
    uint8_t *buf=malloc((size_t)n);if(!buf){fclose(f);return 2;}
    size_t got=fread(buf,1,(size_t)n,f);fclose(f);
    int ok=got==(size_t)n&&zsat_validate(buf,got,(uint64_t)time(NULL));
    free(buf);puts(ok?"ZSAT VALID":"ZSAT INVALID");return ok?0:1;
}
#endif
