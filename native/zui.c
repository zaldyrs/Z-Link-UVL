#include "zui.h"
static const zui_screen menu[9]={ZUI_HOME,ZUI_MEMORY,ZUI_SAT_LIST,ZUI_APRS,ZUI_RADAR,ZUI_GPS,ZUI_SPECTRUM,ZUI_SYNC,ZUI_SETTINGS};
void zui_init(zui_state*s){if(s)*s=(zui_state){0};}
static void home(zui_state*s){s->screen=ZUI_HOME;s->notice=ZUI_NOTICE_NONE;}
static int sat_available(const zsat_service_db*d,uint64_t now){
 zsat_service v;return d&&zsat_service_get(d,0,now,&v);
}
int zui_pass_matches(const zui_state*s,const zsat_service_db*d,uint32_t i,uint64_t now){
 zsat_service v;
 return s&&zsat_service_get(d,i,now,&v)&&(!s->filter||s->filter==v.mode);
}
static void sat_list(zui_state*s,const zsat_service_db*d,uint64_t now){
 s->screen=ZUI_SAT_LIST;s->selected=0;s->filter=0;
 s->notice=sat_available(d,now)?ZUI_NOTICE_NONE:(d&&d->services?ZUI_NOTICE_STALE:ZUI_NOTICE_NO_DATA);
}
static void select_menu(zui_state*s,const zsat_service_db*d,uint64_t now){
 if(s->menu>=9)s->menu=0;
 if(menu[s->menu]==ZUI_SAT_LIST){sat_list(s,d,now);return;}
 s->screen=menu[s->menu];s->notice=s->screen==ZUI_HOME||s->screen==ZUI_SETTINGS?ZUI_NOTICE_NONE:ZUI_NOTICE_UNAVAILABLE;
}
void zui_key_event(zui_state*s,zui_key k,const zsat_service_db*d,uint64_t now){
 if(!s)return;
 /* PTT is always blocked, including in satellite screens. */
 if(k==ZKEY_PTT){s->notice=ZUI_NOTICE_RX_ONLY;return;}
 if(k==ZKEY_HOME){home(s);return;}
 if(k==ZKEY_MENU){s->screen=ZUI_MENU;s->notice=ZUI_NOTICE_NONE;return;}
 if(k==ZKEY_PF1){s->screen=ZUI_RADAR;s->notice=ZUI_NOTICE_UNAVAILABLE;return;}
 if(k==ZKEY_PF2){s->screen=ZUI_APRS;s->notice=ZUI_NOTICE_UNAVAILABLE;return;}
 if(k==ZKEY_BACK){
  if(s->screen==ZUI_SAT_TRACK){s->screen=ZUI_SAT_LIST;s->notice=ZUI_NOTICE_NONE;}
  else if(s->screen==ZUI_MENU||s->screen==ZUI_HOME)home(s);
  else{s->screen=ZUI_MENU;s->notice=ZUI_NOTICE_NONE;}
  return;
 }
 switch(s->screen){
 case ZUI_HOME:
  if(k==ZKEY_AB)s->vfo^=1;
  if(k==ZKEY_VFO_MR)s->memory_mode^=1;
  break;
 case ZUI_MENU:
  if(s->menu>=9)s->menu=0;
  if(k==ZKEY_LEFT)s->menu=(s->menu+8)%9;
  if(k==ZKEY_RIGHT)s->menu=(s->menu+1)%9;
  if(k==ZKEY_UP)s->menu=(s->menu+6)%9;
  if(k==ZKEY_DOWN)s->menu=(s->menu+3)%9;
  if(k==ZKEY_SELECT)select_menu(s,d,now);
  break;
 case ZUI_SAT_LIST:
  if(!sat_available(d,now)){s->notice=d&&d->services?ZUI_NOTICE_STALE:ZUI_NOTICE_NO_DATA;break;}
  if(k==ZKEY_LEFT||k==ZKEY_RIGHT){
   s->filter=(s->filter+(k==ZKEY_LEFT?2:1))%3;
   s->selected=0;
  }
  while(s->selected<d->nav.count&&!zui_pass_matches(s,d,s->selected,now))s->selected++;
  if(s->selected>=d->nav.count){s->notice=ZUI_NOTICE_NO_DATA;break;}
  if(k==ZKEY_UP||k==ZKEY_DOWN){
   int step=k==ZKEY_DOWN?1:-1;
   for(int i=(int)s->selected+step;i>=0&&(uint32_t)i<d->nav.count;i+=step){
    if(zui_pass_matches(s,d,i,now)){s->selected=(uint32_t)i;break;}
   }
  }
  if(k==ZKEY_SELECT)s->screen=ZUI_SAT_TRACK;
  s->notice=ZUI_NOTICE_NONE;break;
 case ZUI_SETTINGS:
  if(k==ZKEY_SELECT)s->daylight^=1;
  break;
 default:break;
 }
}
int zui_satellite_view(const zui_state*s,const zsat_service_db*d,uint64_t now,zui_sat_view*out){
 if(!out)return 0;
 *out=(zui_sat_view){0};
 if(!s||!d||(s->screen!=ZUI_SAT_LIST&&s->screen!=ZUI_SAT_TRACK))return 0;
 if(!zsat_nav_pass(&d->nav,s->selected,now,&out->pass)||!zsat_service_get(d,s->selected,now,&out->service)){*out=(zui_sat_view){0};return 0;}
 out->valid=1;
 if(s->screen==ZUI_SAT_TRACK)out->tracking=(uint8_t)zsat_nav_position(&d->nav,s->selected,now,&out->position);
 return 1;
}
const char*zui_screen_title(zui_screen s){
 static const char*const titles[]={"Radio","Z-Link menu","Memory","Satellite passes","Satellite tracking","APRS","Station radar","GPS","Spectrum","Bluetooth sync","Settings"};
 return (unsigned)s<sizeof(titles)/sizeof(titles[0])?titles[s]:"Unknown";
}
