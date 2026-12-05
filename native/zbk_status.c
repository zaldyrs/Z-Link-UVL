#include "zbk_status.h"
static int profile_ok(const zbk_profile*p){
 if(!p||p->board_verified!=1||p->identity_verified!=1||p->calibration_verified!=1)return 0;
 if(p->id_reg>127||p->rssi_reg>127||p->id_reg==p->rssi_reg||!p->id_mask||
    !p->id_expected||p->id_expected==p->id_mask||(p->id_expected&~p->id_mask))return 0;
 if(p->rssi_shift>15||!p->rssi_mask||!p->step_half_db||p->step_half_db>8)return 0;
 uint32_t field=(uint32_t)p->rssi_mask>>p->rssi_shift;
 return field&&(field&(field+1u))==0&&(field<<p->rssi_shift)==p->rssi_mask;
}
int zbk_rssi_decode(const zbk_profile*p,uint16_t raw,int16_t*out){
 if(!out||!profile_ok(p))return 0;
 int32_t half=(int32_t)((raw&p->rssi_mask)>>p->rssi_shift)*p->step_half_db+p->offset_half_db;
 if(half<-320||half>40)return 0;
 *out=(int16_t)(half/2);return 1;
}
static int fail(zbk_status*s){
 s->active=0;s->fault=1;
 if(s->board)zboard_stop(s->board);
 return -1;
}
static int identity(zbk_status*s){
 uint16_t a=0,b=0;const zbk_profile*p=&s->profile;
 if(zbk4829_read(s->bus,s->board,s->ops,p->id_reg,&a)!=1||
    zbk4829_read(s->bus,s->board,s->ops,p->id_reg,&b)!=1)return fail(s);
 if(a==0||a==0xffff||b==0||b==0xffff||
    (a&p->id_mask)!=p->id_expected||(b&p->id_mask)!=p->id_expected)return fail(s);
 return 1;
}
int zbk_status_open(zbk_status*s,const zbk_profile*p,zbk4829_bus*bus,zboard*b,const zbk4829_ops*o,void*c,int(*sq)(void*,uint8_t*)){
 if(!s)return 0;
 *s=(zbk_status){0};
 if(!profile_ok(p)||!bus||!b||!o||!sq||b->state!=ZBOARD_READY||bus->fault)return 0;
 s->profile=*p;s->bus=bus;s->board=b;s->ops=o;s->squelch_ctx=c;s->squelch=sq;
 if(identity(s)!=1)return -1;
 s->active=1;return 1;
}
int zbk_status_sample(void*ctx,zrx_sample*out){
 zbk_status*s=ctx;
 if(!s||!out||s->fault||!s->active)return -1;
 if(!zboard_poll(s->board))return fail(s);
 uint16_t raw=0;
 int result=zbk4829_read(s->bus,s->board,s->ops,s->profile.rssi_reg,&raw);
 if(result!=1)return fail(s);
 zrx_sample next={0};uint8_t sq=255;
 if(!zbk_rssi_decode(&s->profile,raw,&next.rssi_dbm))return fail(s);
 result=s->squelch(s->squelch_ctx,&sq);
 if(!zboard_poll(s->board))return fail(s);
 if(result==0)return 0;
 if(result!=1||sq>1)return fail(s);
 next.squelch_open=sq;*out=next;return 1;
}
