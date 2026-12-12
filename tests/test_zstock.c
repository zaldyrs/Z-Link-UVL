#include "zstock.h"
#include <assert.h>
#include <string.h>
static uint8_t data[ZTYT_CODEPLUG_BYTES],original[ZTYT_CODEPLUG_BYTES];
static zstock session;
static unsigned reads,fail,found,errors;
static int snapshot(void*ctx,uint32_t offset,void*out,size_t n){
 assert(ctx==data&&n<=48&&offset+n<=sizeof data);
 if(++reads==fail)return 0;
 memcpy(out,data+offset,n);
 return 1;
}
static void rect(void*ctx,int x,int y,int w,int h,uint16_t color){
 (void)ctx;(void)color;
 assert(x>=0&&y>=0&&x+w<=240&&y+h<=320);
}
static void text(void*ctx,int x,int y,const char*label,uint16_t color,unsigned scale){
 (void)ctx;(void)color;
 assert(x>=0&&y>=0&&x+6*scale*strlen(label)<=240&&y+7*scale<=320);
 if(!strcmp(label,"1000 145.500000 FM"))found++;
 if(!strcmp(label,"MEMORY READ ERROR"))errors++;
}
static const zui_canvas canvas={0,rect,text};
static void press(zui_key key){
 assert(zstock_key(&session,key)==ZSTOCK_HANDLED);
}
static void fixture(unsigned layout){
 memset(data,255,sizeof data);
 memset(data+0xd000,0,125);
 memcpy(data+(layout==1?0x13b00:0x16b00),"EDG1",4);
 data[layout==1?0x13b04:0x16b04]=(uint8_t)layout;
 data[0xd425]=(uint8_t)(layout-1);
 data[0xd000+124]=128;
 uint8_t*r=data+999*48;
 uint32_t hz=145500000;
 for(unsigned i=0;i<4;i++)r[i]=(uint8_t)(hz>>(24-8*i));
 r[37]=0;memcpy(r+8,"LAST",5);
 for(unsigned kind=0;kind<2;kind++){
  unsigned base=kind?(layout==1?0x11000:0x12000):0x10000;
  data[base]=layout==1?231:3;data[base+1]=layout==1?3:231;
  unsigned mask=layout==1?(kind?0x12800:0x12000):(kind?0x15000:0x14000);
  data[mask+999*2*layout]=254;
 }
 memcpy(original,data,sizeof data);
}
int main(void){
 for(unsigned layout=1;layout<=2;layout++){
  fixture(layout);
  assert(zstock_open(&session,snapshot,data));
  assert(session.app.ui.daylight==(layout==1));
  for(unsigned i=ZKEY_AB;i<=ZKEY_PTT+1;i++)
   assert(zstock_key(&session,(zui_key)i)==ZSTOCK_FORWARD);
  press(ZKEY_LEFT);press(ZKEY_SELECT);
  assert(session.app.ui.screen==ZUI_SETTINGS);
  press(ZKEY_DOWN);assert(session.app.ui.setting==3);
  press(ZKEY_UP);assert(session.app.ui.setting==0);
  assert(zstock_key(&session,ZKEY_PF1)==ZSTOCK_FORWARD);
  press(ZKEY_BACK);press(ZKEY_RIGHT);
  press(ZKEY_RIGHT);press(ZKEY_SELECT);
  assert(session.page_valid&&session.page.first==0);
  press(ZKEY_UP);assert(session.page.first==992&&session.page.rows[7].channel==999);
  unsigned before=reads;found=0;
  assert(zstock_draw(&session,&canvas)&&found==1&&reads==before);
  press(ZKEY_DOWN);assert(!session.page.first);
  for(unsigned kind=1;kind<=2;kind++){
   press(ZKEY_SELECT);
   assert(session.page_valid&&session.page.kind==kind&&session.page.rows[0].channel==999);
   press(ZKEY_LEFT);assert(session.page.group==layout*16-1);
   press(ZKEY_RIGHT);assert(!session.page.group);
  }
  fail=reads+1;press(ZKEY_DOWN);assert(!session.page_valid&&!session.page.present[0]);
  errors=0;assert(zstock_draw(&session,&canvas)&&errors==1);
  press(ZKEY_SELECT);assert(session.page_valid&&!session.page.kind);
  press(ZKEY_BACK);assert(zstock_key(&session,ZKEY_BACK)==ZSTOCK_RETURN);
  assert(!session.source.read&&!zstock_draw(&session,&canvas));
  assert(zstock_key(&session,ZKEY_SELECT)==ZSTOCK_FORWARD);
  assert(zstock_open(&session,snapshot,data));
  assert(zstock_key(&session,ZKEY_SELECT)==ZSTOCK_RETURN);
  assert(!memcmp(data,original,sizeof data));
 }
 data[0xd425]=255;assert(!zstock_open(&session,snapshot,data));
 data[0xd425]=0;memcpy(data+0x13b00,"EDG1\x01",5);
 assert(!zstock_open(&session,snapshot,data)&&!session.open);
 return 0;
}
