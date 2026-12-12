#include "zfactory.h"
#include <stdio.h>
static uint32_t be32(const uint8_t*p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
int zfactory_read(const ztyt_stream*s,unsigned ch,zfactory_channel*out){
 if(!out)return -1;
 uint8_t raw[48],scan;int result=ztyt_stream_channel(s,ch,raw,&scan);
 if(result!=1)return result;
 zfactory_channel next={0};next.channel=(uint16_t)ch;next.rx.hz=be32(raw);next.rx.mode=(zrx_mode)(raw[37]&7u);next.scan=scan;
 if(next.rx.hz<108000000u||next.rx.hz>660000000u||(unsigned)next.rx.mode>ZRX_NAM)return -1;
 for(unsigned i=0;i<24&&raw[8+i]&&raw[8+i]!=255;i++){unsigned c=raw[8+i];next.name[i]=(char)(c>=32&&c<=126?c:'?');}
 *out=next;return 1;
}
int zfactory_page_read(const ztyt_stream*s,unsigned kind,unsigned group,unsigned first,zfactory_page*out){
 if(!out||!ztyt_stream_groups(s)||kind>2||(kind&&group>=ztyt_stream_groups(s))||(!kind&&group))return -1;
 unsigned total=kind?128u:1000u;
 if(first>=total||first%ZFACTORY_PAGE_ROWS)return -1;
 zfactory_page page={0};page.first=(uint16_t)first;page.total=(uint16_t)total;page.kind=(uint8_t)kind;page.group=(uint8_t)group;
 for(unsigned i=0;i<ZFACTORY_PAGE_ROWS&&first+i<total;i++){
  uint16_t ch=(uint16_t)(first+i);
  if(kind){
   int result=ztyt_stream_member(s,kind-1,group,ch,&ch);
   if(result<0)return -1;
   if(!result)continue;
   uint32_t bits=0;
   if(ztyt_stream_mask(s,kind-1,ch,&bits)!=1||!(bits&(UINT32_C(1)<<group)))return -1;
  }
  int result=zfactory_read(s,ch,&page.rows[i]);
  if(result<0||(kind&&!result))return -1;
  page.present[i]=(uint8_t)(result==1);
 }
 *out=page;return 1;
}
void zfactory_draw(const zfactory_page*p,const zui_canvas*c,unsigned daylight){
 if(!p||!c||!c->text||!c->rect)return;
 uint16_t bg=daylight?0xffff:0x0062,fg=daylight?0x1106:0xffff,accent=daylight?0x03f3:0x1e35;
 c->rect(c->ctx,0,0,240,320,bg);
 char line[40];
 if(p->kind)snprintf(line,sizeof line,"%s %u   %u-%u/%u",p->kind==1?"ZONE":"SCAN LIST",
  (unsigned)p->group+1,(unsigned)p->first+1,(unsigned)p->first+8,(unsigned)p->total);
 else snprintf(line,sizeof line,"MEMORY %u-%u/%u",(unsigned)p->first+1,(unsigned)p->first+8,(unsigned)p->total);
 c->text(c->ctx,8,8,line,accent,1);
 static const char*const mode[]={"FM","NFM","AM","NAM"};
 for(unsigned i=0;i<ZFACTORY_PAGE_ROWS;i++){
  int y=32+31*(int)i;
  if(!p->present[i]){c->text(c->ctx,8,y,"EMPTY",fg,1);continue;}
  const zfactory_channel*r=&p->rows[i];
  snprintf(line,sizeof line,"%03u %lu.%06lu %s",(unsigned)r->channel+1,(unsigned long)(r->rx.hz/1000000u),(unsigned long)(r->rx.hz%1000000u),(unsigned)r->rx.mode<4?mode[r->rx.mode]:"?");
  c->text(c->ctx,8,y,line,accent,1);c->text(c->ctx,8,y+12,r->name,fg,1);
 }
 c->text(c->ctx,8,282,p->kind?"READ ONLY  U/D PAGE  L/R GROUP":"READ ONLY  U/D PAGE",fg,1);
 c->text(c->ctx,8,300,p->kind==1?"BACK   SELECT SCAN LIST":p->kind==2?"BACK   SELECT MEMORY":"BACK   SELECT ZONES",accent,1);
}
