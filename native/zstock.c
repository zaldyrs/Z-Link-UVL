#include "zstock.h"
#include <string.h>

void zstock_close(zstock*s){
 if(s)memset(s,0,sizeof *s);
}

int zstock_open(zstock*s,ztyt_read_fn read,void*ctx){
 if(!s)return 0;
 zstock_close(s);
 if(!ztyt_stream_open(&s->source,read,ctx))return 0;
 uint8_t theme;
 if(read(ctx,0xd425,&theme,1)!=1||theme>1){
  zstock_close(s);
  return 0;
 }
 zapp_init(&s->app);
 s->app.ui.stock_keys=1;
 s->app.ui.daylight=theme==0;
 s->app.ui.screen=ZUI_MENU;
 s->open=1;
 return 1;
}

/* A failed group read must not leave the previous group on screen. */
static void load(zstock*s,unsigned kind,unsigned group,unsigned first){
 s->page_valid=zfactory_page_read(&s->source,kind,group,first,&s->page)==1;
 if(!s->page_valid)memset(&s->page,0,sizeof s->page);
}

static void browse(zstock*s,zui_key key){
 if(!s->page_valid){
  if(key==ZKEY_SELECT)load(s,0,0,0);
  return;
 }
 unsigned kind=s->page.kind,group=s->page.group,first=s->page.first;
 unsigned groups=ztyt_stream_groups(&s->source);
 switch(key){
 case ZKEY_SELECT:kind=(kind+1)%3;group=first=0;break;
 case ZKEY_UP:first=first?first-ZFACTORY_PAGE_ROWS:s->page.total-ZFACTORY_PAGE_ROWS;break;
 case ZKEY_DOWN:first=(first+ZFACTORY_PAGE_ROWS)%s->page.total;break;
 case ZKEY_LEFT:case ZKEY_RIGHT:
  if(!kind||!groups)return;
  group=(group+(key==ZKEY_LEFT?groups-1:1))%groups;first=0;break;
 default:return;
 }
 load(s,kind,group,first);
}

zstock_result zstock_key(zstock*s,zui_key k){
 if(!s||!s->open)return ZSTOCK_FORWARD;
 /* Only screen navigation belongs to this overlay. */
 if(k==ZKEY_HOME||(k==ZKEY_BACK&&s->app.ui.screen==ZUI_MENU)){
  zstock_close(s);
  return ZSTOCK_RETURN;
 }
 switch(k){
 case ZKEY_UP:case ZKEY_DOWN:case ZKEY_LEFT:case ZKEY_RIGHT:
 case ZKEY_MENU:case ZKEY_SELECT:case ZKEY_BACK:break;
 default:return ZSTOCK_FORWARD;
 }
 if(s->app.ui.screen==ZUI_MEMORY&&k!=ZKEY_BACK&&k!=ZKEY_MENU){
  browse(s,k);
  return ZSTOCK_HANDLED;
 }
 zapp_key(&s->app,k);
 if(s->app.ui.screen==ZUI_HOME){
  zstock_close(s);
  return ZSTOCK_RETURN;
 }
 if(s->app.ui.screen==ZUI_MEMORY)load(s,0,0,0);
 return ZSTOCK_HANDLED;
}

int zstock_draw(const zstock*s,const zui_canvas*c){
 if(!s||!s->open||!c||!c->rect||!c->text)return 0;
 if(s->app.ui.screen!=ZUI_MEMORY)zapp_draw(&s->app,c);
 else if(s->page_valid)zfactory_draw(&s->page,c,s->app.ui.daylight);
 else{
  zui_palette p=zui_colors(&s->app.ui);
  c->rect(c->ctx,0,0,240,320,p.bg);
  c->text(c->ctx,8,40,"MEMORY READ ERROR",p.error,1);
  c->text(c->ctx,8,300,"BACK    SELECT RETRY",p.fg,1);
 }
 return 1;
}
