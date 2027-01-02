/* Native MicroPython executes runtime source, requests via FreeRTOS queue only.
 * No arbitrary MMIO or actuator enable is exposed to Python. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "FreeRTOS.h"
#include "task.h"
#include "service.h"
#include "sequence_sources.h"
#include "py/runtime.h"
#include "py/mpprint.h"
#include "py/compile.h"
#include "py/lexer.h"
#include "py/gc.h"
#include "py/stackctrl.h"
#include "py/nlr.h"
#include "shared/runtime/gchelper.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define MAIL MM(0x6000)
extern uint32_t legacy_complete(void);
extern void mp_fail(unsigned code);
StaticTask_t mp_tcb;
StackType_t mp_stack[4096];
static uint8_t heap[48*1024] __attribute__((aligned(16)));
static StaticQueue_t reply_tcb;
static uint8_t reply_storage[sizeof(nq_response)];
static QueueHandle_t reply;
static unsigned output_len;
static uint32_t returned;
void gc_collect(void){gc_collect_start();gc_helper_collect_regs_and_stack();gc_collect_end();}
void nlr_jump_fail(void *val){(void)val;mp_fail(0x301);for(;;){}}
mp_uint_t mp_hal_stdout_tx_strn(const char *s,size_t n){
  /* UART output only, not a way to control RTIO. */
  for(size_t i=0;i<n;i++){
    unsigned wait=0;while(!(MM(0x9000)&2)){if(++wait==1000000)mp_fail(0x305);}
    MM(0x9008)=(unsigned char)s[i];
  }
  output_len+=n;return n;
}
void mp_hal_stdout_tx_str(const char *s){mp_hal_stdout_tx_strn(s,strlen(s));}
void mp_hal_stdout_tx_strn_cooked(const char *s,size_t n){mp_hal_stdout_tx_strn(s,n);}
int mp_hal_stdin_rx_chr(void){return -1;}
static uint32_t bounded(mp_obj_t x,uint32_t lo,uint32_t hi){
 mp_int_t i=mp_obj_get_int(x);
 if(i<0||(uint32_t)i<lo||(uint32_t)i>hi)mp_raise_ValueError(MP_ERROR_TEXT("range"));
 return (uint32_t)i;
}
static nq_response request(nq_request *r){
 nq_response o;r->reply=reply;
 /* Timeout here is fatal to the simulation firmware, never reuse the queue
  * until the response arrives; it may already be executing. */
 if(!nq_service_send(r,100)||xQueueReceive(reply,&o,2000)!=pdPASS)mp_fail(0x306);
 if(o.rc==NQ_RANGE)mp_raise_ValueError(MP_ERROR_TEXT("range"));
 if(o.rc!=NQ_OK)mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("RTIO fault or not ready"));
 return o;
}
static mp_obj_t dc_write(mp_obj_t codes,mp_obj_t delay){
 size_t n;mp_obj_t *items;mp_obj_get_array(codes,&n,&items);
 if(n!=48)mp_raise_ValueError(MP_ERROR_TEXT("48 DAC codes required"));
 nq_request r={0};r.op=NQ_DC;r.a=bounded(delay,2,50000000);
 for(unsigned i=0;i<48;i++)r.dc[i]=(uint16_t)bounded(items[i],0,65535);
 (void)request(&r);return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(dc_write_obj,dc_write);
static mp_obj_t adc_read(void){
 nq_request r={0};r.op=NQ_ADC;nq_response o=request(&r);
 mp_obj_t a[8];for(unsigned i=0;i<8;i++)a[i]=mp_obj_new_int(o.adc[i]);
 return mp_obj_new_tuple(8,a);
}
static MP_DEFINE_CONST_FUN_OBJ_0(adc_read_obj,adc_read);
static mp_obj_t spad_read(mp_obj_t ion,mp_obj_t window){
 nq_request r={0};r.op=NQ_SPAD;r.a=bounded(ion,0,11);r.b=bounded(window,1,50000000);
 nq_response o=request(&r);
 /* Current minimal MicroPython port has no arbitrary-precision integers. */
 if(o.count>0x3fffffffu)mp_raise_msg(&mp_type_RuntimeError,MP_ERROR_TEXT("SPAD count overflow"));
 return mp_obj_new_int_from_uint(o.count);
}
static MP_DEFINE_CONST_FUN_OBJ_2(spad_read_obj,spad_read);
static mp_obj_t dds_profile(size_t n,const mp_obj_t *a){
 (void)n;nq_request r={0};r.op=NQ_DDS_PROFILE;r.a=bounded(a[0],0,12);r.b=bounded(a[1],0,399999999);
 r.phase=(uint16_t)bounded(a[2],0,65535);r.amp=(uint16_t)bounded(a[3],0,65535);
 (void)request(&r);return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_VAR_BETWEEN(dds_profile_obj,4,4,dds_profile);
/* Static caller-owned storage is immutable until the sole service task replies. */
static nq_step plan_buffer[NQ_MAX_PLAN];
static mp_obj_t run_plan(mp_obj_t obj){
 size_t n;mp_obj_t *items;mp_obj_get_array(obj,&n,&items);
 if(!n||n>NQ_MAX_PLAN)mp_raise_ValueError(MP_ERROR_TEXT("plan length"));
 for(size_t i=0;i<n;i++){
   size_t m;mp_obj_t *a;mp_obj_get_array(items[i],&m,&a);
   if(m!=5)mp_raise_ValueError(MP_ERROR_TEXT("plan shape"));
   plan_buffer[i]=(nq_step){bounded(a[0],1,3),bounded(a[1],0,1),bounded(a[2],80,15360),bounded(a[3],0,65535),bounded(a[4],0,65535)};
 }
 nq_request r={0};r.op=NQ_SEQUENCE;r.plan=plan_buffer;r.a=n;
 nq_response o=request(&r);
 mp_obj_t counts[2]={mp_obj_new_int_from_uint(o.counts[0]),mp_obj_new_int_from_uint(o.counts[1])};
 return mp_obj_new_tuple(2,counts);
}
static MP_DEFINE_CONST_FUN_OBJ_1(run_plan_obj,run_plan);
static mp_obj_t result(mp_obj_t n){returned=bounded(n,0,65535);return mp_const_none;}
static MP_DEFINE_CONST_FUN_OBJ_1(result_obj,result);
#define BIND(name) mp_store_global(qstr_from_str(#name),MP_OBJ_FROM_PTR(&name##_obj))
static const char script[]=
 "import gc\n"
 "codes = [1200+i for i in range(48)]\n"
 "dc_write(codes,512)\n"
 "assert adc_read() == (65535,)*8\n"
 "assert spad_read(5,128) == 8\n"
 "try:\n"
 "    spad_read(12,128)\n"
 "except ValueError:\n"
 "    pass\n"
 "else:\n"
 "    raise RuntimeError('range check missing')\n"
 "try:\n"
 "    dds_profile(0,100000000,0,100)\n"
 "except RuntimeError:\n"
 "    pass\n"
 "else:\n"
 "    raise RuntimeError('DDS uninitialized')\n"
 "gc.collect()\n"
 "print('V227 Python RTIO OK')\n"
 "result(227)\n";
static const char locked[]=
 "try:\n"
 "    spad_read(0,128)\n"
 "except RuntimeError:\n"
 "    result(228)\n"
 "else:\n"
 "    raise RuntimeError('interlock not enforced')\n";
static void execute(const char *s,size_t n){
 nlr_buf_t nlr;
 if(nlr_push(&nlr)==0){
  mp_lexer_t *lex=mp_lexer_new_from_str_len(qstr_from_str("<v227>"),s,n,0);
  qstr name=lex->source_name;
  mp_parse_tree_t tree=mp_parse(lex,MP_PARSE_FILE_INPUT);
  mp_obj_t f=mp_compile(&tree,name,false);
  mp_call_function_0(f);nlr_pop();
 }else{mp_obj_print_exception(&mp_plat_print,MP_OBJ_FROM_PTR(nlr.ret_val));mp_fail(0x303);}
}
void micropython_task(void *arg){
 (void)arg;while(!legacy_complete())vTaskDelay(1);
 reply=xQueueCreateStatic(1,sizeof(nq_response),reply_storage,&reply_tcb);
 configASSERT(reply!=NULL);
 mp_stack_set_top(mp_stack+4096);mp_stack_set_limit(sizeof(mp_stack)-512);
 gc_init(heap,heap+sizeof(heap));mp_init();
 BIND(dc_write);BIND(adc_read);BIND(spad_read);BIND(dds_profile);BIND(result);BIND(run_plan);
 execute(script,sizeof(script)-1);
 configASSERT(returned==227&&output_len>0&&MM(0x8020)==8&&!MM(0x801c));
 configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
 MAIL=0x22800001;
 execute(quantum_src,sizeof(quantum_src)-1);MAIL=0x22800101;
 execute(qasm_src,sizeof(qasm_src)-1);MAIL=0x22800102;
 execute(compiler_src,sizeof(compiler_src)-1);MAIL=0x22800103;
 mp_store_global(qstr_from_str("bell_source"),mp_obj_new_str(bell_src,sizeof(bell_src)-1));
 gc_collect();execute(target_src,sizeof(target_src)-1);
 configASSERT(returned==229&&MM(0x8020)==78&&!MM(0x801c));
 configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
 MAIL=0x22800002;vTaskDelay(1);
 execute(locked,sizeof(locked)-1);
 configASSERT(returned==228&&MM(0x8020)==78&&!MM(0x801c));
 MAIL=0x2280600d;for(;;)vTaskDelay(portMAX_DELAY);
}
void __assert_func(const char *file,int line,const char *func,const char *expr){
 (void)file;(void)func;(void)expr;mp_fail(0x4000u|((unsigned)line&0xfffu));for(;;){}
}
