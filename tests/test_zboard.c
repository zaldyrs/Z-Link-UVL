#include "zboard.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {char trace[80];unsigned n,fail,drop;int inhibited,fail_stop;} mock;
static int op(mock*m,char c){
 assert(m->n+1<sizeof m->trace);m->trace[m->n++]=c;m->trace[m->n]=0;
 if(m->n==m->drop)m->inhibited=0;
 return m->n!=m->fail;
}
static int inhibit(void*p){mock*m=p;int ok=op(m,'I');if(ok)m->inhibited=1;return ok;}
static int verify(void*p){mock*m=p;return op(m,'V')&&m->inhibited;}
static int ident(void*p){return op(p,'B');}
static int display(void*p){return op(p,'D');}
static int rx(void*p){return op(p,'R');}
static int rxstop(void*p){mock*m=p;return op(m,'r')&&!m->fail_stop;}
static int dstop(void*p){return op(p,'d');}
static zboard_ops ops(mock*m){return (zboard_ops){m,inhibit,verify,ident,display,rx,rxstop,dstop};}
int main(void){
 zboard b;mock m={0};zboard_ops o=ops(&m);zboard_init(&b,&o);
 assert(zboard_start(&b)&&b.state==ZBOARD_READY);
 assert(!strcmp(m.trace,"IVBVDVRV"));
 assert(!zboard_start(&b));assert(zboard_poll(&b));
 assert(zboard_stop(&b)&&b.state==ZBOARD_IDLE);
 assert(!strcmp(m.trace,"IVBVDVRVVIrdV"));
 for(unsigned i=1;i<=8;i++){
  m=(mock){0};m.fail=i;o=ops(&m);zboard_init(&b,&o);
  assert(!zboard_start(&b)&&b.state==ZBOARD_FAULT);
  assert(!zboard_start(&b)&&!zboard_poll(&b));
  assert(m.inhibited);
  if(i<=5)assert(!strchr(m.trace,'R'));
  if(i>=7)assert(strchr(m.trace,'r'));
  if(i>=5)assert(strchr(m.trace,'d'));
 }
 for(unsigned i=2;i<=8;i+=2){
  m=(mock){0};m.drop=i;o=ops(&m);zboard_init(&b,&o);
  assert(!zboard_start(&b)&&b.state==ZBOARD_FAULT&&m.inhibited);
 }
 m=(mock){0};o=ops(&m);zboard_init(&b,&o);assert(zboard_start(&b));
 m.inhibited=0;assert(!zboard_poll(&b)&&b.state==ZBOARD_FAULT&&m.inhibited);
 m=(mock){0};o=ops(&m);zboard_init(&b,&o);assert(zboard_start(&b));
 m.fail_stop=1;assert(!zboard_stop(&b)&&b.cleanup_failed&&b.rx_attempted);
 m.fail_stop=0;assert(!zboard_stop(&b)&&!b.rx_attempted&&b.state==ZBOARD_FAULT);
 m=(mock){0};o=ops(&m);o.identify=0;zboard_init(&b,&o);
 assert(!zboard_start(&b)&&b.error==ZBOARD_BAD_OPS&&!strchr(m.trace,'R'));
 zboard_init(&b,0);assert(!zboard_start(&b)&&b.cleanup_failed);
 puts("normal startup/shutdown; 8 injected callback failures; 4 interlock losses; runtime loss; cleanup retry; missing adapters PASS");
 return 0;
}
