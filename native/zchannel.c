#include "zchannel.h"
#include <string.h>
static int band(uint32_t f){return (f>=136000000u&&f<=174000000u)||(f>=400000000u&&f<=470000000u);}
int zchannel_valid(const zchannel*c){
 if(!c||!band(c->rx_hz)||(c->tx_hz&&!band(c->tx_hz))||c->narrow>1||c->skip>1)return 0;
 if(c->ctcss_tenths&&(c->ctcss_tenths<670||c->ctcss_tenths>2541))return 0;
 unsigned i=0;
 for(;i<sizeof(c->name)&&c->name[i];i++){unsigned x=(unsigned char)c->name[i];if(x<32||x>126)return 0;}
 return i>0&&i<sizeof(c->name);
}
void zchannel_init(zchannel_db*d){if(d)memset(d,0,sizeof(*d));}
int zchannel_save(zchannel_db*d,unsigned slot,const zchannel*c){
 if(!d||slot>=ZCHANNEL_CAPACITY||!zchannel_valid(c)||d->count>ZCHANNEL_CAPACITY)return 0;
 if(!d->used[slot]){if(d->count==ZCHANNEL_CAPACITY)return 0;d->count++;}
 d->entries[slot]=*c;d->used[slot]=1;return 1;
}
int zchannel_get(const zchannel_db*d,unsigned slot,zchannel*out){
 if(!out)return 0;
 *out=(zchannel){0};
 if(!d||slot>=ZCHANNEL_CAPACITY||!d->used[slot]||!zchannel_valid(&d->entries[slot]))return 0;
 *out=d->entries[slot];return 1;
}
int zchannel_delete(zchannel_db*d,unsigned slot){
 if(!d||slot>=ZCHANNEL_CAPACITY||!d->used[slot]||!d->count||d->count>ZCHANNEL_CAPACITY)return 0;
 d->entries[slot]=(zchannel){0};d->used[slot]=0;d->count--;return 1;
}
int zchannel_next(const zchannel_db*d,unsigned after,int direction,unsigned*out){
 if(!d||!out||after>=ZCHANNEL_CAPACITY||(direction!=1&&direction!=-1))return 0;
 unsigned i=after;
 for(unsigned n=0;n<ZCHANNEL_CAPACITY;n++){
  i=(i+(direction==1?1:ZCHANNEL_CAPACITY-1))%ZCHANNEL_CAPACITY;
  if(d->used[i]&&zchannel_valid(&d->entries[i])&&!d->entries[i].skip){*out=i;return 1;}
 }
 return 0;
}
void zradio_init(zradio_state*s){if(s)*s=(zradio_state){0};}
int zradio_set_vfo(zradio_state*s,unsigned side,const zchannel*c){
 if(!s||side>1||!zchannel_valid(c))return 0;
 s->vfo[side]=*c;s->mode[side]=0;return 1;
}
int zradio_select_memory(zradio_state*s,const zchannel_db*d,unsigned side,unsigned slot){
 zchannel c;
 if(!s||side>1||!zchannel_get(d,slot,&c))return 0;
 s->memory[side]=(uint16_t)slot;s->mode[side]=1;return 1;
}
int zradio_current(const zradio_state*s,const zchannel_db*d,zchannel*out){
 if(!out)return 0;
 *out=(zchannel){0};
 if(!s||s->active>1||s->mode[s->active]>1)return 0;
 if(s->mode[s->active])return zchannel_get(d,s->memory[s->active],out);
 if(!zchannel_valid(&s->vfo[s->active]))return 0;
 *out=s->vfo[s->active];return 1;
}
