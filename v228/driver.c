#include "sequence.h"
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
    *count=R(0x930c);
    uint64_t deadline;TRY(now(d,&deadline));deadline+=4096;
    W(0x802c,(uint32_t)deadline);W(0x8030,(uint32_t)(deadline>>32));W(0x8034,1);
    TRY(waitreg(d,0x8038,4,0));
    if((R(0x8038)&15)!=0||R(0x803c)!=ion)return fault(d,NQ_FAULT);
    return NQ_OK;
}

/* Queue all edges before onset. The hardware scheduler, not Python/RTOS,
 * sets the width of each candidate pulse. Only the sole worker calls this.
 * Inter-block gaps remain variable (SPI, RTOS waits). All real gates tied off.
 */
static int push_at(nq_driver *d,uint64_t ts,uint32_t addr,uint32_t data){
    uint64_t t;
    if(!healthy(d))return fault(d,NQ_FAULT);
    TRY(now(d,&t));
    if(ts-t<256||ts<=t)return fault(d,NQ_TIMEOUT);
    W(0x8008,(uint32_t)ts);W(0x800c,(uint32_t)(ts>>32));
    W(0x8010,addr);W(0x8014,data);W(0x8018,1);
    return NQ_OK;
}
static int pulse(nq_driver *d,uint32_t mask,uint32_t width,int ion,uint32_t *count){
    uint64_t epoch;
    if(!healthy(d))return fault(d,NQ_FAULT);
    TRY(now(d,&epoch));epoch+=32768;
    uint32_t next=R(EVENTS)+(ion<0?2:3);
    TRY(push_at(d,epoch,0x9018,mask));
    if(ion>=0)TRY(push_at(d,epoch+32,0x9028,((uint32_t)ion<<28)|width));
    TRY(push_at(d,epoch+width+(ion>=0?32:0),0x9018,0));
    TRY(waitreg(d,EVENTS,0xffffffffu,next));
    if(ion>=0){
        TRY(waitreg(d,STATUS,1u<<15,0));
        *count=R(0x930c);
        /* Drain each SPAD InputCollector event so long sequences do not fill it. */
        uint64_t deadline;TRY(now(d,&deadline));deadline+=4096;
        W(0x802c,(uint32_t)deadline);W(0x8030,(uint32_t)(deadline>>32));W(0x8034,1);
        TRY(waitreg(d,0x8038,4,0));
        if((R(0x8038)&15)!=0||R(0x803c)!=(uint32_t)ion)return fault(d,NQ_FAULT);
    }
    return NQ_OK;
}
int nq_sequence(nq_driver *d,const nq_step *p,unsigned n,uint32_t counts[2]){
    if(!p||!counts||n==0||n>NQ_MAX_PLAN)return NQ_RANGE;
    unsigned measured=0;
    /* Full validation before any DDS init or command. */
    for(unsigned i=0;i<n;i++){
      nq_step s=p[i];
      if(s.ion>1||s.kind<1||s.kind>3||s.ticks<80||s.ticks>15360)return NQ_RANGE;
      if(s.kind==3){
        if(s.ticks!=128||s.pa||s.pb||(measured&(1u<<s.ion)))return NQ_RANGE;
        measured|=1u<<s.ion;
      }else if(measured||(s.kind==2&&s.ion)||(s.kind==1&&s.pb))return NQ_RANGE;
    }
    if(!healthy(d))return fault(d,NQ_FAULT);
    for(unsigned b=0;b<4;b++)TRY(nq_dds_init(d,b));
    counts[0]=counts[1]=0;
    for(unsigned i=0;i<n;i++){
      nq_step s=p[i];
      if(s.kind==1){
        unsigned ch=2*s.ion;uint32_t hz=70000000+20000*s.ion;uint16_t amp=1000+10*s.ion;
        TRY(nq_dds_profile(d,ch,hz,0,amp));
        TRY(nq_dds_profile(d,ch+1,hz+1000,s.pa,amp));
        TRY(pulse(d,3u<<ch,s.ticks,-1,0));
      }else if(s.kind==2){
        TRY(nq_dds_profile(d,0,69999000,s.pa,1128));
        TRY(nq_dds_profile(d,1,70001000,s.pa,1128));
        TRY(nq_dds_profile(d,2,70019000,s.pb,1128));
        TRY(nq_dds_profile(d,3,70021000,s.pb,1128));
        TRY(pulse(d,15,s.ticks,-1,0));
      }else{
        unsigned ch=2*s.ion;
        TRY(nq_dds_profile(d,ch,62000000,0,1000));
        TRY(nq_dds_profile(d,ch+1,63000000,0,1000));
        TRY(pulse(d,3u<<ch,s.ticks,s.ion,&counts[s.ion]));
      }
    }
    return NQ_OK;
}
