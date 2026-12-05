#include "zgps.h"
#include "zchannel.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int gps(const char*body,uint64_t now,zgps_fix*f){
 char s[100];unsigned cs=0;for(const char*p=body;*p;p++)cs^=(unsigned char)*p;
 int n=snprintf(s,sizeof(s),"$%s*%02X\r\n",body,cs);assert(n>0&&n<(int)sizeof(s));
 return zgps_decode_gga(s,(size_t)n,now,f);
}
int main(void){
 zgps_fix f;
 assert(gps("GNGGA,175100.250,0630.0000,S,10648.0000,E,1,08,0.9,250.5,M,0.0,M,,",100,&f));
 assert(f.valid&&f.lat_e6==-6500000&&f.lon_e6==106800000&&f.altitude_mm==250500&&f.satellites==8&&f.hdop_centi==90);
 assert(f.utc_ms_of_day==64260250&&zgps_fresh(&f,105,5)&&!zgps_fresh(&f,106,5)&&!zgps_fresh(&f,99,5));
 assert(gps("GPGGA,175101,,,,,0,00,,,,,,,",101,&f)&&!f.valid);
 assert(!gps("GPGGA,175101,0660.0000,S,10648.0000,E,1,08,0.9,250.5,M,0.0,M,,",100,&f)&&!f.valid);
 assert(!gps("GPGGA,256000,0630.0000,S,10648.0000,E,1,08,0.9,250.5,M,0.0,M,,",100,&f));
 assert(!zgps_decode_gga("$GPGGA,123*00",13,100,&f)&&!f.valid);
 zchannel_db d;zchannel_init(&d);zchannel a={145500000,0,0,1,0,"LOCAL"},b={437800000,145990000,670,1,0,"ISS"},out;
 assert(zchannel_save(&d,0,&a)&&zchannel_save(&d,199,&b)&&d.count==2);
 assert(zchannel_save(&d,0,&a)&&d.count==2);
 unsigned i;assert(zchannel_next(&d,199,1,&i)&&i==0);assert(zchannel_next(&d,0,-1,&i)&&i==199);
 b.skip=1;assert(zchannel_save(&d,199,&b));assert(zchannel_next(&d,0,1,&i)&&i==0);
 zradio_state r;zradio_init(&r);assert(!zradio_current(&r,&d,&out));
 assert(zradio_set_vfo(&r,0,&a)&&zradio_select_memory(&r,&d,1,199));
 assert(zradio_current(&r,&d,&out)&&out.rx_hz==145500000);
 r.active=1;assert(zradio_current(&r,&d,&out)&&out.rx_hz==437800000);
 assert(zchannel_delete(&d,199)&&!zradio_current(&r,&d,&out));
 assert(!zchannel_delete(&d,199)&&d.count==1);
 b.rx_hz=1;assert(!zchannel_save(&d,3,&b));
 memset(a.name,'X',sizeof(a.name));assert(!zchannel_valid(&a));
 return 0;
}
