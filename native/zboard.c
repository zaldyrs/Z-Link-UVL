#include "zboard.h"
void zboard_init(zboard*b,const zboard_ops*o){
 if(!b)return;
 zboard_ops copy={0};if(o)copy=*o;
 *b=(zboard){0};b->ops=copy;
}
static int complete(const zboard_ops*o){
 return o->inhibit&&o->verify_inhibit&&o->identify&&o->display_init&&o->rx_init_muted&&o->rx_stop&&o->display_stop;
}
static int locked(zboard*b){
 return b->ops.verify_inhibit&&b->ops.verify_inhibit(b->ops.ctx)==1;
}
static int cleanup(zboard*b){
 zboard_ops*o=&b->ops;int ok=1;
 /* Attempt inhibition even if a later shutdown callback fails. */
 if(!o->inhibit||o->inhibit(o->ctx)!=1)ok=0;
 if(b->rx_attempted){
  if(!o->rx_stop||o->rx_stop(o->ctx)!=1)ok=0;else b->rx_attempted=0;
 }
 if(b->display_attempted){
  if(!o->display_stop||o->display_stop(o->ctx)!=1)ok=0;else b->display_attempted=0;
 }
 if(!locked(b))ok=0;
 if(!ok)b->cleanup_failed=1;
 return ok;
}
static int fault(zboard*b,zboard_error e){
 b->state=ZBOARD_FAULT;b->error=e;cleanup(b);return 0;
}
static int minimal(zboard*b){
 zboard_ops*o=&b->ops;
 if(!o->inhibit||!o->verify_inhibit||!o->identify)return fault(b,ZBOARD_BAD_OPS);
 if(o->inhibit(o->ctx)!=1||!locked(b))return fault(b,ZBOARD_INHIBIT);
 if(o->identify(o->ctx)!=1)return fault(b,ZBOARD_IDENTITY);
 if(!locked(b))return fault(b,ZBOARD_INHIBIT);
 b->state=ZBOARD_IDENTITY_READY;return 1;
}
static int display_stage(zboard*b,int recheck){
 zboard_ops*o=&b->ops;
 if(!o->display_init||!o->display_stop)return fault(b,ZBOARD_BAD_OPS);
 if(recheck&&!locked(b))return fault(b,ZBOARD_INHIBIT);
 b->display_attempted=1;
 if(o->display_init(o->ctx)!=1)return fault(b,ZBOARD_DISPLAY);
 if(!locked(b))return fault(b,ZBOARD_INHIBIT);
 b->state=ZBOARD_DISPLAY_READY;return 1;
}
static int rx_stage(zboard*b,int recheck){
 zboard_ops*o=&b->ops;
 if(!o->rx_init_muted||!o->rx_stop)return fault(b,ZBOARD_BAD_OPS);
 if(recheck&&!locked(b))return fault(b,ZBOARD_INHIBIT);
 b->rx_attempted=1;
 if(o->rx_init_muted(o->ctx)!=1)return fault(b,ZBOARD_RX);
 if(!locked(b))return fault(b,ZBOARD_INHIBIT);
 b->state=ZBOARD_READY;return 1;
}
int zboard_start_minimal(zboard*b){
 if(!b||b->state!=ZBOARD_IDLE)return 0;
 return minimal(b);
}
int zboard_enable_display(zboard*b){
 if(!b||b->state!=ZBOARD_IDENTITY_READY)return 0;
 return display_stage(b,1);
}
int zboard_enable_rx(zboard*b){
 if(!b||b->state!=ZBOARD_DISPLAY_READY)return 0;
 return rx_stage(b,1);
}
int zboard_start(zboard*b){
 if(!b||b->state!=ZBOARD_IDLE)return 0;
 if(!complete(&b->ops))return fault(b,ZBOARD_BAD_OPS);
 /* Synchronous legacy path retains original check and callback sequence. */
 return minimal(b)&&display_stage(b,0)&&rx_stage(b,0);
}
int zboard_poll_stage(zboard*b){
 if(!b||(b->state!=ZBOARD_IDENTITY_READY&&b->state!=ZBOARD_DISPLAY_READY&&b->state!=ZBOARD_READY))return 0;
 if(!locked(b))return fault(b,ZBOARD_INHIBIT);
 return 1;
}
int zboard_poll(zboard*b){
 if(!b||b->state!=ZBOARD_READY)return 0;
 return zboard_poll_stage(b);
}
int zboard_stop(zboard*b){
 if(!b)return 0;
 if(!cleanup(b)){
  if(b->state!=ZBOARD_FAULT)b->error=ZBOARD_SHUTDOWN;
  b->state=ZBOARD_FAULT;return 0;
 }
 if(b->state==ZBOARD_FAULT)return 0; /* fault remains latched */
 b->state=ZBOARD_IDLE;b->error=ZBOARD_NONE;return 1;
}
