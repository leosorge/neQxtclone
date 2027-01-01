/* Simulation-only typed RTIO executor. Enabled exclusively by the boot test harness,
 * never by console commands or a physical deployment. No generic address writes. */
#include <stdint.h>
#include "py/runtime.h"
#include "FreeRTOS.h"
#include "task.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define MAIL MM(0x6000)
static int sim_allowed;
void v216_test_enable(int v){sim_allowed=v;}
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
static mp_obj_t sim_batch(mp_obj_t id,mp_obj_t batch){
    allowed();
    uint32_t idx=checked(id,255);
    size_t n;mp_obj_t *items;
    mp_obj_get_array(batch,&n,&items);
    if(!n||n>14)mp_raise_ValueError(MP_ERROR_TEXT("fixture batch length"));
    uint32_t off[14],addr[14],val[14],prev=0;
    for(size_t i=0;i<n;i++){
        mp_obj_t *a;mp_obj_get_array_fixed_n(items[i],4,&a);
        uint32_t t=checked(a[0],10000),k=checked(a[1],12),ch=checked(a[2],47),v=checked(a[3],125000000);
        if((i==0&&t!=0)||(i&&t<prev+80))mp_raise_ValueError(MP_ERROR_TEXT("fixture event spacing"));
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
        case 9:addr[i]=0x5014;if(ch||v>=12)goto bad;break;
        case 10:addr[i]=0x5004;if(ch||v<1||v>10000)goto bad;break;
        case 11:addr[i]=0x5008;if(ch||v<1||v>10000)goto bad;break;
        case 12:addr[i]=0x5000;if(ch||v!=1)goto bad;break;
        default:goto bad;
        }
    }
    if(MM(0x801c)||MM(0x5018)&1)mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("fixture peripheral busy or faulted"));
    MAIL=0x21610000u|idx;
    uint32_t before=MM(0x8020);
    uint64_t base=read64(0x8000)+16384;
    for(size_t i=0;i<n;i++)submit(base+off[i],addr[i],val[i]);
    for(unsigned wait=0;wait<8&&MM(0x8020)<before+n;wait++)vTaskDelay(1);
    if(MM(0x801c)||MM(0x8020)!=before+n){
        MAIL=0x21630001u;
        mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("fixture RTIO mismatch"));
    }
    /* The wrapper can report a fixed registered pipeline offset; independently
     * check every exact relative spacing from the RTL trace on the host. */
    int64_t delta=(int64_t)(read64(0x8024)-(base+off[n-1]));
    MAIL=0x21620000u|((uint32_t)delta&0xffffu);
    if(delta < -8 || delta > 8)
        mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("fixture RTIO latency"));
    allowed();
    return mp_obj_new_int((mp_int_t)n);
bad: mp_raise_ValueError(MP_ERROR_TEXT("fixture event schema"));
}
static MP_DEFINE_CONST_FUN_OBJ_2(sim_batch_obj,sim_batch);
static mp_obj_t sim_spad(void){
    allowed();
    if((MM(0x5018)&3)!=2)mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("SPAD result unavailable"));
    uint32_t count=MM(0x500c),bit=MM(0x5010),ion=MM(0x5014);
    uint64_t t=read64(0x8000)+200000;
    MM(0x802c)=(uint32_t)t;MM(0x8030)=(uint32_t)(t>>32);MM(0x8034)=1;
    unsigned limit=20000;
    while(MM(0x8038)&4){if(!limit--)mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("SPAD input timeout"));}
    if(MM(0x8038)||MM(0x803c)!=ion||!read64(0x8040))
        mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("SPAD input mismatch"));
    mp_obj_t a[3]={mp_obj_new_int_from_uint(count),mp_obj_new_int_from_uint(bit),mp_obj_new_int_from_uint(ion)};
    return mp_obj_new_tuple(3,a);
}
static MP_DEFINE_CONST_FUN_OBJ_0(sim_spad_obj,sim_spad);
void v216_bind(void){
    mp_store_global(qstr_from_str("sim_batch"),MP_OBJ_FROM_PTR(&sim_batch_obj));
    mp_store_global(qstr_from_str("sim_spad"),MP_OBJ_FROM_PTR(&sim_spad_obj));
}
