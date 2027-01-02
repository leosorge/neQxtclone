#include "driver.h"
#define STATUS 0x9300
#define INIT 0x9304
#define PROFILE 0x9308
#define ERR 0x801c
#define EVENTS 0x8020
#define PERMIT 2u
#define HW_FAULT ((1u<<3)|(1u<<8)|(1u<<10)|(1u<<13))
#define LEAD 4096u
#define LIMIT 100000000u
#define R(a) d->read(d->ctx,(a))
#define W(a,v) d->write(d->ctx,(a),(v))
static int fault(nq_driver *d,int rc){d->faulted=1;return rc;}
static int healthy(nq_driver *d){
    uint32_t s=R(STATUS);
    return !d->faulted&&(s&PERMIT)&&!(s&HW_FAULT)&&!R(ERR);
}
static int now(nq_driver *d,uint64_t *v){
    for(unsigned i=0;i<8;i++){
        uint32_t h=R(0x8004),l=R(0x8000);
        if(h==R(0x8004)){*v=((uint64_t)h<<32)|l;return NQ_OK;}
    }
    return fault(d,NQ_TIMEOUT);
}
static int waitreg(nq_driver *d,uint32_t addr,uint32_t mask,uint32_t expected){
    uint64_t start,t;
    if(now(d,&start))return NQ_TIMEOUT;
    for(uint32_t n=0;n<d->polls;n++){
        if(!healthy(d))return fault(d,NQ_FAULT);
        if((R(addr)&mask)==expected)return NQ_OK;
        if(now(d,&t)||t-start>LIMIT)break;
        if(d->yield)d->yield(d->ctx);
    }
    return fault(d,NQ_TIMEOUT);
}
static int event(nq_driver *d,uint32_t address,uint32_t data){
    uint64_t ts;
    if(!healthy(d))return fault(d,NQ_FAULT);
    if(now(d,&ts))return NQ_TIMEOUT;
    ts+=LEAD;
    uint32_t next=R(EVENTS)+1u;
    W(0x8008,(uint32_t)ts);W(0x800c,(uint32_t)(ts>>32));
    W(0x8010,address);W(0x8014,data);W(0x8018,1);
    /* One event in flight. CPU must not modify staging until accepted. */
    return waitreg(d,EVENTS,0xffffffffu,next);
}
#define TRY(e) do{int rc=(e);if(rc)return rc;}while(0)
int nq_dc(nq_driver *d,const uint16_t code[48],uint32_t delay){
    if(!code||delay<2||delay>LIMIT/2)return NQ_RANGE;
    if(!healthy(d))return fault(d,NQ_FAULT);
    TRY(waitreg(d,0x910c,1,1));
    for(unsigned n=0;n<16;n++){
        W(0x9100,(uint32_t)code[n]|((uint32_t)code[n+16]<<16));
        W(0x9104,(n<<16)|code[n+32]);
    }
    TRY(waitreg(d,0x9108,65535,65535));
    TRY(event(d,0x9000,0));
    TRY(waitreg(d,STATUS,(1u<<5),(1u<<5)));
    TRY(event(d,0x9004,delay));
    return waitreg(d,0x910c,1,1);
}
int nq_dds_init(nq_driver *d,unsigned board){
    if(board>3)return NQ_RANGE;
    if(!healthy(d))return fault(d,NQ_FAULT);
    if(R(INIT)&(1u<<board))return NQ_OK;
    TRY(waitreg(d,STATUS,(1u<<2)|(1u<<9),0));
    TRY(event(d,0x9030,board));
    return waitreg(d,INIT,1u<<board,1u<<board);
}
int nq_dds_profile(nq_driver *d,unsigned ch,uint32_t hz,uint16_t phase,uint16_t amp){
    if(ch>12||hz>=400000000)return NQ_RANGE;
    if(!healthy(d))return fault(d,NQ_FAULT);
    if((R(INIT)&15)!=15)return NQ_STATE;
    TRY(waitreg(d,STATUS,(1u<<2)|(1u<<9),0));
    W(0x9200+8*ch,hz);W(0x9204+8*ch,((uint32_t)amp<<16)|phase);
    TRY(event(d,0x9010,ch));
    TRY(waitreg(d,PROFILE,1u<<ch,1u<<ch));
    TRY(event(d,0x9014,ch==12?0:1+ch/4));
    TRY(waitreg(d,PROFILE,1u<<ch,0));
    return waitreg(d,PROFILE,1u<<(16+ch),1u<<(16+ch));
}
int nq_adc(nq_driver *d,uint16_t out[8]){
    if(!out)return NQ_RANGE;
    TRY(waitreg(d,STATUS,1u<<11,0));
    TRY(event(d,0x9020,0));
    TRY(waitreg(d,STATUS,1u<<11,0));
    for(unsigned i=0;i<4;i++){uint32_t v=R(0x9310+4*i);out[2*i]=(uint16_t)v;out[2*i+1]=(uint16_t)(v>>16);}
    return NQ_OK;
}
int nq_spad(nq_driver *d,unsigned ion,uint32_t window,uint32_t *count){
    if(ion>11||!window||window>LIMIT/2||!count)return NQ_RANGE;
    TRY(waitreg(d,STATUS,1u<<15,0));
    TRY(event(d,0x9028,(ion<<28)|window));
    TRY(waitreg(d,STATUS,1u<<15,0));
    *count=R(0x930c);return NQ_OK;
}
