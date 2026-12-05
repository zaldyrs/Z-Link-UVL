#include "zaprs.h"
#include <math.h>
#include <string.h>
#define PI 3.14159265358979323846
static int coordinate(int32_t lat,int32_t lon){return lat>=-90000000&&lat<=90000000&&lon>=-180000000&&lon<=180000000;}
static int digit(uint8_t c){return c>='0'&&c<='9';}
static int address(const uint8_t*p,char*out){
 unsigned n=0;int pad=0;
 for(unsigned i=0;i<6;i++){
  if(p[i]&1)return 0;
  unsigned c=p[i]>>1;
  if(c==' '){pad=1;continue;}
  if(pad||!((c>='A'&&c<='Z')||(c>='0'&&c<='9')))return 0;
  if(out)out[n]=(char)c;
  n++;
 }
 if(!n)return 0;
 unsigned ssid=(p[6]>>1)&15;
 if(out){if(ssid){out[n++]='-';if(ssid>=10)out[n++]='1';out[n++]=(char)('0'+ssid%10);}out[n]=0;}
 return 1;
}
static int position(const uint8_t*p,unsigned degrees,int max,char pos,char neg,int32_t*out){
 unsigned d=0;for(unsigned i=0;i<degrees;i++){if(!digit(p[i]))return 0;d=d*10+p[i]-'0';}
 if(!digit(p[degrees])||!digit(p[degrees+1])||p[degrees+2]!='.'||!digit(p[degrees+3])||!digit(p[degrees+4]))return 0;
 unsigned m=(p[degrees]-'0')*1000+(p[degrees+1]-'0')*100+(p[degrees+3]-'0')*10+p[degrees+4]-'0';
 if(d>(unsigned)max||m>=6000||(d==(unsigned)max&&m))return 0;
 char h=(char)p[degrees+5];if(h!=pos&&h!=neg)return 0;
 int32_t v=(int32_t)(d*1000000u+(m*10000u+30u)/60u);
 *out=h==neg?-v:v;return 1;
}
int zaprs_decode(const uint8_t*f,size_t n,uint64_t now,zaprs_station*out){
 if(!out)return 0;
 *out=(zaprs_station){0};
 if(!f||n<36||n>330||!now)return 0;
 if((f[6]&1)||!address(f,0))return 0;
 zaprs_station s={0};if(!address(f+7,s.call))return 0;
 size_t at=14;uint8_t last=f[13];unsigned paths=0;
 while(!(last&1)){
  if(n-at<7||paths++>=8||!address(f+at,0))return 0;
  last=f[at+6];at+=7;
 }
 if(n-at<22||f[at]!=0x03||f[at+1]!=0xf0)return 0;
 const uint8_t*p=f+at+2;
 if(p[0]!='!'&&p[0]!='=')return 0;
 if(!position(p+1,2,90,'N','S',&s.lat_e6)||!position(p+10,3,180,'E','W',&s.lon_e6))return 0;
 if(!(p[9]=='/'||p[9]=='\\'||(p[9]>='0'&&p[9]<='9')||(p[9]>='A'&&p[9]<='Z'))||p[19]<33||p[19]>126)return 0;
 s.symbol_table=(char)p[9];s.symbol=(char)p[19];s.heard_utc=now;*out=s;return 1;
}
void zaprs_init(zaprs_db*d){if(d)*d=(zaprs_db){0};}
int zaprs_update(zaprs_db*d,const zaprs_station*s){
 if(!d||!s||d->count>ZAPRS_CAPACITY||!s->call[0]||!memchr(s->call,0,sizeof(s->call))||!coordinate(s->lat_e6,s->lon_e6)||!s->heard_utc)return 0;
 for(unsigned i=0;i<d->count;i++)if(!strcmp(d->rows[i].call,s->call)){
  if(s->heard_utc<d->rows[i].heard_utc)return 0;
  uint8_t saved=d->rows[i].saved;d->rows[i]=*s;d->rows[i].saved=saved;return 1;
 }
 unsigned i=d->count;
 if(i==ZAPRS_CAPACITY){
  for(unsigned j=0;j<d->count;j++)if(!d->rows[j].saved&&(i==ZAPRS_CAPACITY||d->rows[j].heard_utc<d->rows[i].heard_utc))i=j;
  if(i==ZAPRS_CAPACITY||s->heard_utc<d->rows[i].heard_utc)return 0;
 }else d->count++;
 d->rows[i]=*s;d->rows[i].saved=0;return 1;
}
int zaprs_save(zaprs_db*d,unsigned i,int save){if(!d||d->count>ZAPRS_CAPACITY||i>=d->count)return 0;d->rows[i].saved=save?1:0;return 1;}
int zaprs_delete(zaprs_db*d,unsigned i){if(!d||d->count>ZAPRS_CAPACITY||i>=d->count)return 0;for(unsigned j=i;j+1<d->count;j++)d->rows[j]=d->rows[j+1];d->rows[--d->count]=(zaprs_station){0};return 1;}
int zaprs_relative(int32_t lat,int32_t lon,const zaprs_station*s,double*km,double*bearing){
 if(!s||!km||!bearing||!coordinate(lat,lon)||!coordinate(s->lat_e6,s->lon_e6))return 0;
 double k=PI/180000000.0,a=lat*k,b=s->lat_e6*k,dl=((double)s->lon_e6-lon)*k;
 double x=sin((b-a)/2),y=sin(dl/2),h=x*x+cos(a)*cos(b)*y*y;
 if(h<0)h=0;
 if(h>1)h=1;
 *km=6371.0088*2*asin(sqrt(h));
 double by=sin(dl)*cos(b),bx=cos(a)*sin(b)-sin(a)*cos(b)*cos(dl);
 /* Undefined bearing for coincident/antipodal locations represented by -1. */
 *bearing=(fabs(bx)+fabs(by)<1e-12)?-1:fmod(atan2(by,bx)*180/PI+360,360);
 return 1;
}
