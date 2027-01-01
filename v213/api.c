/* V2.13 simulation-only typed MicroPython interface; no generic register writes,
 * arm or clear-fault API. C harness owns arm, hardware interlock owns fault.
 * Numeric values are register codes, not calibrated voltages or optical power. */
#include <stdint.h>
#include "py/runtime.h"
#include "FreeRTOS.h"
#include "task.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define BIND(name) mp_store_global(qstr_from_str(#name),MP_OBJ_FROM_PTR(&name##_obj))
static uint32_t bounded(mp_obj_t v, uint32_t lo, uint32_t hi) {
    mp_int_t i=mp_obj_get_int(v);
    if(i<0||(uint32_t)i<lo||(uint32_t)i>hi) mp_raise_ValueError(MP_ERROR_TEXT("register range"));
    return (uint32_t)i;
}
static void permitted(void) {
    if(!MM(4)||!MM(8)||MM(12)) mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("not armed or interlock"));
}
static void idle_spad(void) {
    if(MM(0x5018)&1) mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("SPAD busy"));
}
static mp_obj_t rf_config(mp_obj_t hz) {
    uint32_t h=bounded(hz,1,125000000); MM(0x1004)=h;
    return mp_obj_new_int(MM(0x1004));
}
static MP_DEFINE_CONST_FUN_OBJ_1(rf_config_obj,rf_config);
static mp_obj_t rf_enable(mp_obj_t on) {
    uint32_t b=bounded(on,0,1);if(b)permitted();MM(0x1000)=b;return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(rf_enable_obj,rf_enable);
static mp_obj_t rf_monitor(void) {return mp_obj_new_int_from_uint(MM(0x1008));}
static MP_DEFINE_CONST_FUN_OBJ_0(rf_monitor_obj,rf_monitor);
static mp_obj_t dc_stage(mp_obj_t i,mp_obj_t code) {
    uint32_t n=bounded(i,0,47),c=bounded(code,0,65535);MM(0x2100+4*n)=c;return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(dc_stage_obj,dc_stage);
static mp_obj_t dc_commit(void) {permitted();MM(0x2000)=1;return mp_obj_new_int_from_uint(MM(0x2004));}
static MP_DEFINE_CONST_FUN_OBJ_0(dc_commit_obj,dc_commit);
static mp_obj_t dc_read(mp_obj_t i) {return mp_obj_new_int(MM(0x2200+4*bounded(i,0,47)));}
static MP_DEFINE_CONST_FUN_OBJ_1(dc_read_obj,dc_read);
static mp_obj_t laser_config(size_t n,const mp_obj_t *a) {
    (void)n;uint32_t i=bounded(a[0],0,11),f=bounded(a[1],1,125000000),p=bounded(a[2],0,65535),m=bounded(a[3],0,65535);
    MM(0x3100+16*i)=f; MM(0x3104+16*i)=p; MM(0x3108+16*i)=m;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(laser_config_obj,4,4,laser_config);
static mp_obj_t laser_mask(mp_obj_t m) {uint32_t b=bounded(m,0,4095);if(b)permitted();MM(0x3000)=b;return mp_const_none;}
static MP_DEFINE_CONST_FUN_OBJ_1(laser_mask_obj,laser_mask);
static mp_obj_t oven_config(mp_obj_t x) {MM(0x4004)=bounded(x,0,65535);return mp_obj_new_int(MM(0x4004));}
static MP_DEFINE_CONST_FUN_OBJ_1(oven_config_obj,oven_config);
static mp_obj_t oven_enable(mp_obj_t on) {uint32_t b=bounded(on,0,1);if(b)permitted();MM(0x4000)=b;return mp_const_none;}
static MP_DEFINE_CONST_FUN_OBJ_1(oven_enable_obj,oven_enable);
static mp_obj_t spad_config(mp_obj_t ion,mp_obj_t window,mp_obj_t threshold) {
    uint32_t i=bounded(ion,0,11),w=bounded(window,1,125000000),t=bounded(threshold,1,125000000);
    idle_spad();MM(0x5014)=i;MM(0x5004)=w;MM(0x5008)=t;return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(spad_config_obj,spad_config);
static mp_obj_t spad_start(void) {permitted();idle_spad();MM(0x5000)=1;return mp_const_none;}
static MP_DEFINE_CONST_FUN_OBJ_0(spad_start_obj,spad_start);
static mp_obj_t spad_result(void) {
    if((MM(0x5018)&3)!=2) mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("SPAD result not ready"));
    mp_obj_t a[3]={mp_obj_new_int_from_uint(MM(0x500c)),mp_obj_new_int(MM(0x5010)),mp_obj_new_int(MM(0x5014))};
    return mp_obj_new_tuple(3,a);
}
static MP_DEFINE_CONST_FUN_OBJ_0(spad_result_obj,spad_result);
static uint64_t now64(void) {
    uint32_t h,l,h2;do {h=MM(0x8004);l=MM(0x8000);h2=MM(0x8004);}while(h!=h2);
    return ((uint64_t)h<<32)|l;
}
static void submit(uint64_t t,uint32_t addr,uint32_t data) {
    MM(0x8008)=(uint32_t)t;MM(0x800c)=(uint32_t)(t>>32);MM(0x8010)=addr;MM(0x8014)=data;MM(0x8018)=1;
}
static uint32_t pending_until;
static mp_obj_t rtio_sequence(mp_obj_t delay,mp_obj_t spacing) {
    /* Five pre-approved operations. Keep queue single-owner and prevent overlap. */
    uint32_t d=bounded(delay,4096,10000000),s=bounded(spacing,80,100000);
    permitted();idle_spad();
    uint64_t t=now64()+d;
    if(pending_until && (int32_t)((uint32_t)now64()-pending_until)<0)
        mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("sequence pending"));
    if(MM(0x801c)) mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("RTIO fault"));
    pending_until=(uint32_t)(t+4*s);
    submit(t,0x1000,0);submit(t+s,0x2000,1);submit(t+2*s,0x3000,0);
    submit(t+3*s,0x4000,0);submit(t+4*s,0x5000,1);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(rtio_sequence_obj,rtio_sequence);
static mp_obj_t rtio_count(void) {return mp_obj_new_int_from_uint(MM(0x8020));}
static MP_DEFINE_CONST_FUN_OBJ_0(rtio_count_obj,rtio_count);
static mp_obj_t rtio_input(void) {
    uint64_t t=now64()+200000;MM(0x802c)=(uint32_t)t;MM(0x8030)=(uint32_t)(t>>32);MM(0x8034)=1;
    unsigned limit=20000;
    while(MM(0x8038)&4) {if(!limit--)mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("RTIO input timeout"));}
    if(MM(0x8038)||!MM(0x8040))mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("RTIO input error"));
    return mp_obj_new_int_from_uint(MM(0x803c));
}
static MP_DEFINE_CONST_FUN_OBJ_0(rtio_input_obj,rtio_input);
static mp_obj_t fault_status(void) {return mp_obj_new_int(MM(12));}
static MP_DEFINE_CONST_FUN_OBJ_0(fault_status_obj,fault_status);
void neqxt_bind_api(void) {
    BIND(rf_config);BIND(rf_enable);BIND(rf_monitor);BIND(dc_stage);BIND(dc_commit);BIND(dc_read);
    BIND(laser_config);BIND(laser_mask);BIND(oven_config);BIND(oven_enable);
    BIND(spad_config);BIND(spad_start);BIND(spad_result);BIND(rtio_sequence);BIND(rtio_count);BIND(rtio_input);BIND(fault_status);
}
