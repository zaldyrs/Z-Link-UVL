#include "zaprs.h"
#include <assert.h>
#include <string.h>
#include <math.h>
#include <stdio.h>
static void addr(uint8_t*p,const char*call,unsigned ssid,int last){
 size_t n=strlen(call);for(unsigned i=0;i<6;i++)p[i]=(uint8_t)((i<n?call[i]:' ')<<1);
 p[6]=(uint8_t)(0x60|(ssid<<1)|last);
}
int main(void){
 uint8_t f[330]={0};addr(f,"APRS",0,0);addr(f+7,"N0CALL",7,0);addr(f+14,"WIDE1",1,1);
 f[21]=3;f[22]=0xf0;const char*msg="!0630.00S/10648.00E>test";
 memcpy(f+23,msg,strlen(msg));size_t n=23+strlen(msg);
 zaprs_station s;assert(zaprs_decode(f,n,100,&s));
 assert(!strcmp(s.call,"N0CALL-7")&&s.lat_e6==-6500000&&s.lon_e6==106800000&&s.symbol=='>');
 for(size_t i=0;i<43;i++)assert(!zaprs_decode(f,i,100,&s));
 f[23]='@';assert(!zaprs_decode(f,n,100,&s));f[23]='!';
 f[24]=' ';assert(!zaprs_decode(f,n,100,&s));f[24]='0';
 f[22]=0xcf;assert(!zaprs_decode(f,n,100,&s));f[22]=0xf0;
 assert(zaprs_decode(f,n,100,&s));
 double km,b;assert(zaprs_relative(s.lat_e6,s.lon_e6,&s,&km,&b)&&km<1e-8&&b==-1);
 assert(zaprs_relative(-6600000,106800000,&s,&km,&b)&&fabs(km-11.1195)<0.01&&b<0.01);
 zaprs_db d;zaprs_init(&d);assert(zaprs_update(&d,&s)&&d.count==1);
 assert(zaprs_save(&d,0,1));s.heard_utc=101;assert(zaprs_update(&d,&s)&&d.rows[0].saved);
 s.heard_utc=99;assert(!zaprs_update(&d,&s));
 for(unsigned i=1;i<ZAPRS_CAPACITY;i++){snprintf(s.call,sizeof(s.call),"TEST%u",i);s.heard_utc=102+i;assert(zaprs_update(&d,&s));}
 assert(d.count==ZAPRS_CAPACITY);strcpy(s.call,"NEW");s.heard_utc=200;assert(zaprs_update(&d,&s));assert(d.rows[0].saved&&!strcmp(d.rows[1].call,"NEW"));
 for(unsigned i=0;i<d.count;i++)assert(zaprs_save(&d,i,1));
 strcpy(s.call,"OTHER");assert(!zaprs_update(&d,&s));
 assert(zaprs_delete(&d,0)&&d.count==ZAPRS_CAPACITY-1);
 return 0;
}
