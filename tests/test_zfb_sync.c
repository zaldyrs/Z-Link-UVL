#include "zfb.h"
#include "zsync.h"
#include "zapp.h"
#include <assert.h>
#include <string.h>
static uint16_t full[240*320],strip[240*16+2];
static zapp app;
static void w32(uint8_t*p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
static size_t frame(uint8_t*f,uint32_t id,uint32_t off,const uint8_t*p,unsigned n){
 memcpy(f,"ZSYN",4);w32(f+4,id);w32(f+8,off);f[12]=(uint8_t)n;f[13]=(uint8_t)(n>>8);f[14]=f[15]=0;w32(f+16,zsync_crc32(p,n));memcpy(f+20,p,n);return 20+n;
}
int main(void){
 zfb fb;zapp_init(&app);
 zchannel c={145500000,0,0,1,0,"TEST"};assert(zradio_set_vfo(&app.radio,0,&c));
 assert(zfb_init(&fb,full,240*320,0,320));
 zui_canvas canvas=zfb_canvas(&fb);zapp_draw(&app,&canvas);
 unsigned nonzero=0;for(unsigned i=0;i<240*320;i++)if(full[i]==0xffff)nonzero++;assert(nonzero>50);
 for(unsigned y=0;y<320;y+=16){
  strip[0]=0x1234;strip[240*16+1]=0x5678;
  assert(zfb_init(&fb,strip+1,240*16,y,16));canvas=zfb_canvas(&fb);zapp_draw(&app,&canvas);
  assert(!memcmp(strip+1,full+y*240,240*16*sizeof(uint16_t)));
  assert(strip[0]==0x1234&&strip[240*16+1]==0x5678);
 }
 canvas.rect(canvas.ctx,-100,-100,10000,10000,0xffff);
 assert(strip[0]==0x1234&&strip[240*16+1]==0x5678);
 assert(!zfb_init(&fb,strip,1,0,16));
 uint8_t staging[32]={0},pkt[ZSYNC_MAX_FRAME],data[]={1,2,3,4,5,6,7};
 zsync_rx r;zsync_init(&r,staging,sizeof(staging));uint32_t crc=zsync_crc32(data,sizeof(data));
 assert(zsync_crc32((const uint8_t*)"123456789",9)==0xcbf43926u);
 assert(!zsync_begin(&r,0,1,99,sizeof(data),crc));
 assert(!zsync_begin(&r,1,4,99,sizeof(data),crc));
 assert(zsync_begin(&r,1,1,99,sizeof(data),crc));
 size_t n=frame(pkt,99,0,data,3);assert(zsync_frame(&r,pkt,n)&&r.received==3);
 assert(!zsync_frame(&r,pkt,n)&&r.received==3);
 assert(!zsync_finish(&r,99));
 n=frame(pkt,99,3,data+3,4);pkt[20]^=1;assert(!zsync_frame(&r,pkt,n));pkt[20]^=1;
 assert(zsync_frame(&r,pkt,n)&&zsync_finish(&r,99)&&r.complete);
 assert(!memcmp(staging,data,sizeof(data)));
 assert(!zsync_begin(&r,1,1,100,7,crc));
 zsync_abort(&r);assert(!r.complete&&!r.active&&!staging[0]);
 assert(zsync_begin(&r,1,1,100,7,crc^1));
 n=frame(pkt,100,0,data,7);assert(zsync_frame(&r,pkt,n));
 assert(!zsync_finish(&r,100)&&!r.active&&!r.complete&&!staging[0]);
 return 0;
}
