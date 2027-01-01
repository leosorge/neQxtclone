/* Simulation-only typed RTIO executor. Enabled exclusively by the boot test harness,
 * never by console commands or a physical deployment. No generic address writes. */
#include <stdint.h>
#include "py/runtime.h"
#include "FreeRTOS.h"
#include "task.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define MAIL MM(0x6000)
static int sim_allowed;
void v217_test_enable(int v){sim_allowed=v;}
static void allowed(void){
    if(!sim_allowed||!MM(4)||!MM(8)||MM(12))
        mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("simulation executor disabled"));
}
static uint32_t checked(mp_obj_t obj,uint32_t max){
    mp_int_t i=mp_obj_get_int(obj);
    if(i<0||(uint32_t)i>max)mp_raise_ValueError(MP_ERROR_TEXT("fixture event range"));
    return (uint32_t)i;
}
static uint64_t read64(uint32_t addr){
    uint32_t h,l,h2;
    do{h=MM(addr+4);l=MM(addr);h2=MM(addr+4);}while(h!=h2);
    return ((uint64_t)h<<32)|l;
}
static void submit(uint64_t t,uint32_t addr,uint32_t val){
    MM(0x8008)=(uint32_t)t;MM(0x800c)=(uint32_t)(t>>32);
    MM(0x8010)=addr;MM(0x8014)=val;MM(0x8018)=1;
}
#define MAX_EVENTS 192
#define MAX_PENDING 14
static void fail_run(unsigned code){
    MM(4)=0; /* disarm; queued requests cannot rearm this model */
    MAIL=0x21730000u|code;
    mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("continuous RTIO fault"));
}
static uint32_t take_spad(uint32_t *count,uint32_t *bit,uint32_t *ion){
    if((MM(0x5018)&3)!=2)return 0;
    *count=MM(0x500c); *bit=MM(0x5010); *ion=MM(0x5014);
    uint64_t t=read64(0x8000)+200000;
    MM(0x802c)=(uint32_t)t;MM(0x8030)=(uint32_t)(t>>32);MM(0x8034)=1;
    unsigned limit=20000;
    while(MM(0x8038)&4){if(!limit--)return 0;}
    return !MM(0x8038)&&MM(0x803c)==*ion&&read64(0x8040);
}
static mp_obj_t sim_timeline(mp_obj_t rows){
    allowed();
    size_t n;mp_obj_t *items;
    mp_obj_get_array(rows,&n,&items);
    if(!n||n>MAX_EVENTS)mp_raise_ValueError(MP_ERROR_TEXT("timeline capacity"));
    uint32_t off[MAX_EVENTS],addr[MAX_EVENTS],val[MAX_EVENTS],prev=0;
    unsigned read_at[12],measurements=0;
    uint32_t window=0,threshold=0,ion=0,ions[12];
    for(size_t i=0;i<n;i++){
        mp_obj_t *a;mp_obj_get_array_fixed_n(items[i],4,&a);
        uint32_t t=checked(a[0],2000000),k=checked(a[1],12),ch=checked(a[2],47),v=checked(a[3],125000000);
        if((i==0&&t!=0)||(i&&t<prev+80))mp_raise_ValueError(MP_ERROR_TEXT("timeline spacing"));
        off[i]=t;prev=t;val[i]=v;
        switch(k){
        case 0: addr[i]=0x3000;if(ch||v>4095)goto bad;break;
        case 1:case 2:case 3:
            addr[i]=0x3100+16*ch+4*(k-1);
            if(ch>=12||(k==1?v<1:v>65535))goto bad;
            break;
        case 4:addr[i]=0x1000;if(ch||v>1)goto bad;break;
        case 5:addr[i]=0x4004;if(ch||v>65535)goto bad;break;
        case 6:addr[i]=0x4000;if(ch||v>1)goto bad;break;
        case 7:addr[i]=0x2100+4*ch;if(v>65535)goto bad;break;
        case 8:addr[i]=0x2000;if(ch||v!=1)goto bad;break;
        case 9:addr[i]=0x5014;if(ch||v>=12)goto bad;ion=v;break;
        case 10:addr[i]=0x5004;if(ch||v<80||v>10000)goto bad;window=v;break;
        case 11:addr[i]=0x5008;if(ch||v<1||v>10000)goto bad;threshold=v;break;
        case 12:{
            addr[i]=0x5000;
            if(ch||v!=1||!window||!threshold||threshold>window||measurements>=12||i+1>=n)goto bad;
            mp_obj_t *next;mp_obj_get_array_fixed_n(items[i+1],4,&next);
            if(checked(next[0],2000000)!=t+window||checked(next[1],12)!=0||
               checked(next[2],47)!=0||checked(next[3],125000000)!=0)goto bad;
            read_at[measurements]=i+2;ions[measurements++]=ion;window=threshold=0;
            break;
        }
        default:goto bad;
        }
    }
    if(MM(0x801c)||(MM(0x5018)&1))mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("fixture peripheral busy or faulted"));
    /* Single epoch. No interpreter calls or task sleeps between events.
     * Bounded producer: count retired events and keep at most 14 outstanding.
     * Interrupts remain enabled; missed submission deadline fails closed. */
    MAIL=0x21710001u;
    uint32_t before=MM(0x8020);
    uint64_t base=read64(0x8000)+65536;
    unsigned sent=0,got=0,peak=0;
    uint32_t counts[12],bits[12],actual_ions[12];
    while(1){
        uint32_t done=MM(0x8020)-before;
        if(!MM(4)||!MM(8)||MM(12)||MM(0x801c)||done>sent)fail_run(1);
        uint64_t now=read64(0x8000);
        if(now>base+off[n-1]+300000)fail_run(2);
        if(got<measurements&&done>=read_at[got]){
            if(!take_spad(&counts[got],&bits[got],&actual_ions[got])||actual_ions[got]!=ions[got])
                fail_run(3);
            got++;
        }
        if(done==n)break;
        if(sent<n&&sent-done<MAX_PENDING){
            if(now+256>base+off[sent])fail_run(4);
            submit(base+off[sent],addr[sent],val[sent]);
            sent++;
            if(sent-done>peak)peak=sent-done;
        }
    }
    if(got!=measurements||sent!=n||peak>MAX_PENDING)fail_run(5);
    int64_t delta=(int64_t)(read64(0x8024)-(base+off[n-1]));
    if(delta!=4)fail_run(6);
    MAIL=0x21720000u|peak;
    mp_obj_t rr[12];
    for(unsigned i=0;i<got;i++){
        mp_obj_t a[3]={mp_obj_new_int_from_uint(counts[i]),mp_obj_new_int_from_uint(bits[i]),mp_obj_new_int_from_uint(actual_ions[i])};
        rr[i]=mp_obj_new_tuple(3,a);
    }
    mp_obj_t out[2]={mp_obj_new_int_from_uint(n),mp_obj_new_tuple(got,rr)};
    return mp_obj_new_tuple(2,out);
bad: mp_raise_ValueError(MP_ERROR_TEXT("timeline event schema"));
}
static MP_DEFINE_CONST_FUN_OBJ_1(sim_timeline_obj,sim_timeline);
void v217_bind(void){
    mp_store_global(qstr_from_str("sim_timeline"),MP_OBJ_FROM_PTR(&sim_timeline_obj));
}
