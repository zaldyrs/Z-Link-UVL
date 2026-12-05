#include "zui.h"
#include <assert.h>
#include <string.h>
int main(void){
 zui_state s;zui_sat_view v;
 zui_init(&s);assert(s.screen==ZUI_HOME);
 zui_key_event(&s,ZKEY_AB,0,0);assert(s.vfo==1);
 zui_key_event(&s,ZKEY_VFO_MR,0,0);assert(s.memory_mode==1);
 zui_key_event(&s,ZKEY_MENU,0,0);assert(s.screen==ZUI_MENU);
 zui_key_event(&s,ZKEY_RIGHT,0,0);zui_key_event(&s,ZKEY_RIGHT,0,0);
 assert(s.menu==2);
 zui_key_event(&s,ZKEY_SELECT,0,0);assert(s.screen==ZUI_SAT_LIST&&s.notice==ZUI_NOTICE_NO_DATA);
 assert(!zui_satellite_view(&s,0,0,&v)&&!v.valid);
 zui_key_event(&s,ZKEY_SELECT,0,0);assert(s.screen==ZUI_SAT_LIST);
 zui_key_event(&s,ZKEY_BACK,0,0);assert(s.screen==ZUI_MENU);
 zui_key_event(&s,ZKEY_UP,0,0);assert(s.menu==8);
 zui_key_event(&s,ZKEY_SELECT,0,0);assert(s.screen==ZUI_SETTINGS);
 zui_key_event(&s,ZKEY_SELECT,0,0);assert(s.daylight==1);
 zui_key_event(&s,ZKEY_PF1,0,0);assert(s.screen==ZUI_RADAR&&s.notice==ZUI_NOTICE_UNAVAILABLE);
 zui_key_event(&s,ZKEY_PTT,0,0);assert(s.notice==ZUI_NOTICE_RX_ONLY);
 zui_key_event(&s,ZKEY_HOME,0,0);assert(s.screen==ZUI_HOME);
 assert(!strcmp(zui_screen_title(ZUI_SAT_TRACK),"Satellite tracking"));
 assert(!strcmp(zui_screen_title((zui_screen)99),"Unknown"));
 return 0;
}
