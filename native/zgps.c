#include "zgps.h"
#include <string.h>
typedef struct {const char*p;size_t n;} field;
static int digit(char c){return c>='0'&&c<='9';}
static int hex(char c){if(digit(c))return c-'0';if(c>='A'&&c<='F')return c-'A'+10;if(c>='a'&&c<='f')return c-'a'+10;return -1;}
static int number(field f,unsigned limit,unsigned*out){
 if(!f.n||f.n>8)return 0;
 unsigned v=0;for(size_t i=0;i<f.n;i++){if(!digit(f.p[i]))return 0;unsigned d=(unsigned)(f.p[i]-'0');if(v>(limit-d)/10u&&limit>=d)return 0;if(limit<d)return 0;v=v*10+d;}
 if(v>limit)return 0;
 *out=v;return 1;
}
static int decimal(field f,unsigned scale,int allow_negative,int32_t*out){
 if(!f.n||f.n>14)return 0;
 size_t i=0;int sign=1;if(f.p[0]=='-'){if(!allow_negative)return 0;sign=-1;i++;}
 if(i==f.n||!digit(f.p[i]))return 0;
 uint64_t v=0;while(i<f.n&&digit(f.p[i])){v=v*10+(unsigned)(f.p[i++]-'0');if(v>1000000)return 0;}
 v*=scale;
 if(i<f.n){
  if(f.p[i++]!='.'||i==f.n)return 0;
  unsigned unit=scale;
  for(;i<f.n;i++){if(!digit(f.p[i]))return 0;unit/=10;v+=(unsigned)(f.p[i]-'0')*unit;}
 }
 if(v>2147483647u)return 0;
 *out=sign*(int32_t)v;return 1;
}
static int coord(field f,field hemi,unsigned deg,int32_t*out){
 if(f.n<deg+2||hemi.n!=1)return 0;
 unsigned d,m;int32_t minutes;
 if(!number((field){f.p,deg},deg==2?90:180,&d)||!number((field){f.p+deg,2},59,&m))return 0;
 if(f.n>deg+2&&f.p[deg+2]!='.')return 0;
 if(!decimal((field){f.p+deg,f.n-deg},1000000,0,&minutes)||minutes>=60000000)return 0;
 if(d==(deg==2?90u:180u)&&minutes)return 0;
 char h=hemi.p[0];if(deg==2?(h!='N'&&h!='S'):(h!='E'&&h!='W'))return 0;
 *out=(int32_t)(d*1000000u+(unsigned)(minutes+30)/60u);
 if(h=='S'||h=='W')*out=-*out;
 return 1;
}
static unsigned fields(const char*s,size_t n,uint64_t received,const char*type,field*f){
 if(!s||n<12||n>96||!received||s[0]!='$')return 0;
 while(n&&(s[n-1]=='\r'||s[n-1]=='\n'))n--;
 if(n<10||s[n-3]!='*')return 0;
 int hi=hex(s[n-2]),lo=hex(s[n-1]);if(hi<0||lo<0)return 0;
 unsigned checksum=0;for(size_t i=1;i<n-3;i++)checksum^=(unsigned char)s[i];
 if(checksum!=(unsigned)(hi*16+lo))return 0;
 unsigned count=0;size_t start=1;
 for(size_t i=1;i<=n-3;i++)if(i==n-3||s[i]==','){
  if(count>=15)return 0;
  f[count++]=(field){s+start,i-start};start=i+1;
 }
 if(f[0].n!=5||memcmp(f[0].p+2,type,3))return 0;
 if(!((f[0].p[0]=='G'&&(f[0].p[1]=='P'||f[0].p[1]=='N'||f[0].p[1]=='L'||f[0].p[1]=='A'||f[0].p[1]=='B'))||(f[0].p[0]=='B'&&f[0].p[1]=='D')))return 0;
 return count;
}
static int time_of_day(field f,uint32_t*out){
 unsigned h,m;int32_t sec;
 if(f.n<6||(f.n>6&&f.p[6]!='.'))return 0;
 if(!number((field){f.p,2},23,&h)||!number((field){f.p+2,2},59,&m))return 0;
 if(!decimal((field){f.p+4,f.n-4},1000,0,&sec)||sec>=60000)return 0;
 *out=(h*3600u+m*60u)*1000u+(uint32_t)sec;
 return 1;
}
/* RMC contributes motion only. A void report clears motion without creating a fix. */
int zgps_decode_rmc(const char*s,size_t n,uint64_t received,zgps_motion*out){
 if(!out)return 0;
 *out=(zgps_motion){0};
 field f[15];
 unsigned count=fields(s,n,received,"RMC",f);
 if(count<12||count>14||f[2].n!=1)return 0;
 if(f[2].p[0]=='V')return 1;
 if(f[2].p[0]!='A')return 0;
 if(count>=13&&f[12].n&&(f[12].n!=1||!memchr("ADFR",f[12].p[0],4)))return 0;
 zgps_motion motion={0};
 int32_t lat,lon,speed,course;
 if(!time_of_day(f[1],&motion.utc_ms_of_day)||
    !coord(f[3],f[4],2,&lat)||!coord(f[5],f[6],3,&lon)||
    !decimal(f[7],100,0,&speed)||speed>99999)return 0;
 motion.speed_centi_knots=(uint32_t)speed;
 if(f[8].n){
  if(!decimal(f[8],100,0,&course)||course>=36000)return 0;
  motion.has_course=speed!=0;
  motion.course_cdeg=(uint16_t)course;
 }
 motion.received_utc=received;motion.valid=1;*out=motion;return 1;
}
int zgps_decode_gga(const char*s,size_t n,uint64_t received,zgps_fix*out){
 if(!out)return 0;
 *out=(zgps_fix){0};
 field f[15];
 if(fields(s,n,received,"GGA",f)!=15)return 0;
 unsigned q,sats;if(!number(f[6],8,&q)||!number(f[7],99,&sats))return 0;
 zgps_fix a={0};a.received_utc=received;a.quality=(uint8_t)q;a.satellites=(uint8_t)sats;
 if(!q){*out=a;return 1;}
 /* Only satellite-derived fixes: GPS/DGPS/PPS/RTK fixed or float. */
 if(q>5||f[1].n<6||!coord(f[2],f[3],2,&a.lat_e6)||!coord(f[4],f[5],3,&a.lon_e6))return 0;
 int32_t hdop;
 if(!time_of_day(f[1],&a.utc_ms_of_day))return 0;
 if(!decimal(f[8],100,0,&hdop)||hdop>65535||!decimal(f[9],1000,1,&a.altitude_mm)||f[10].n!=1||f[10].p[0]!='M')return 0;
 a.hdop_centi=(uint16_t)hdop;a.valid=1;*out=a;return 1;
}
int zgps_fresh(const zgps_fix*f,uint64_t now,uint32_t age){return f&&f->valid&&now>=f->received_utc&&now-f->received_utc<=age;}

/* Six-character Maidenhead locator. Clamp exact upper endpoints into the last cell. */
int zgps_grid(int32_t lat,int32_t lon,char out[7]){
 if(!out)return 0;
 out[0]=0;
 if(lat< -90000000||lat>90000000||lon< -180000000||lon>180000000)return 0;
 unsigned x=(unsigned)((lon+180000000LL)*12/1000000);
 unsigned y=(unsigned)((lat+90000000LL)*24/1000000);
 if(x==4320)x--;
 if(y==4320)y--;
 out[0]='A'+x/240;out[1]='A'+y/240;
 out[2]='0'+x/24%10;out[3]='0'+y/24%10;
 out[4]='A'+x%24;out[5]='A'+y%24;out[6]=0;
 return 1;
}
