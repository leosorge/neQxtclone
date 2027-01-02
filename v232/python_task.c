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


void gc_collect(void){gc_collect_start();gc_helper_collect_regs_and_stack();gc_collect_end();}
void nlr_jump_fail(void *val){(void)val;mp_fail(0x301);for(;;){}}
mp_uint_t mp_hal_stdout_tx_strn(const char *s,size_t n){
  /* UART output only, not a way to control RTIO. */
  for(size_t i=0;i<n;i++){
    unsigned wait=0;while(!(MM(0x9000)&2)){if(++wait==1000000)mp_fail(0x305);}
    MM(0x9008)=(unsigned char)s[i];
  }
  return n;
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
/* Program slot is patched in the RAM image by the host, never compiled
 * into RV32 code. Volatile reads prevent constant propagation. */
#define SLOT_SIZE 4096
__attribute__((used,aligned(4))) const volatile unsigned char nq32_program_slot[SLOT_SIZE+12] = {
 'N','Q','3','2','S','R','C','!',0,0,0,0
};
static char user_src[SLOT_SIZE+1];
static int execute_checked(const char *s,size_t n){
 nlr_buf_t nlr;
 if(nlr_push(&nlr)==0){
  mp_lexer_t *lex=mp_lexer_new_from_str_len(qstr_from_str("<v232>"),s,n,0);
  qstr name=lex->source_name;
  mp_parse_tree_t tree=mp_parse(lex,MP_PARSE_FILE_INPUT);
  mp_obj_t f=mp_compile(&tree,name,false);
  mp_call_function_0(f);nlr_pop();return 1;
 }
 mp_obj_print_exception(&mp_plat_print,MP_OBJ_FROM_PTR(nlr.ret_val));return 0;
}
static void require(const char *s,size_t n){if(!execute_checked(s,n))mp_fail(0x303);}
static void uart_flush(void){unsigned wait=0;while(!(MM(0x9000)&2)){if(++wait==1000000)mp_fail(0x305);}}
static void end(unsigned accepted){
 uart_flush();
 MAIL=0x23200002;vTaskDelay(1);
 configASSERT(!MM(0x801c));
 MAIL=accepted?0x2320600d:0x2320bad0;
 for(;;)vTaskDelay(portMAX_DELAY);
}
void micropython_task(void *arg){
 (void)arg;while(!legacy_complete())vTaskDelay(1);
 reply=xQueueCreateStatic(1,sizeof(nq_response),reply_storage,&reply_tcb);
 configASSERT(reply!=NULL);
 mp_stack_set_top(mp_stack+4096);mp_stack_set_limit(sizeof(mp_stack)-512);
 gc_init(heap,heap+sizeof(heap));mp_init();
 MAIL=0x23200001;
 require(quantum_src,sizeof(quantum_src)-1);
 require(qasm_src,sizeof(qasm_src)-1);
 require(compiler_src,sizeof(compiler_src)-1);
 unsigned len=0;for(unsigned i=0;i<4;i++)len|=((unsigned)nq32_program_slot[8+i])<<(8*i);
 if(!len||len>SLOT_SIZE){mp_hal_stdout_tx_str("NQ32_INVALID_SLOT\n");end(0);}
 for(unsigned i=0;i<len;i++)user_src[i]=(char)nq32_program_slot[12+i];
 user_src[len]=0;
 gc_collect();
 MAIL=0x23200100;
 if(!execute_checked(user_src,len)){end(0);}
 MAIL=0x23200101;
 static const char plan[]="if not isinstance(q, QuantumProgram):\n    raise ValueError('q must be QuantumProgram')\nnq32_plan = compile_plan(q)\n";
 if(!execute_checked(plan,sizeof(plan)-1)){end(0);}
 /* Bind only for the trusted wrapper after source compilation. No direct MMIO. */
 mp_store_global(qstr_from_str("nq32_submit"),MP_OBJ_FROM_PTR(&run_plan_obj));
 static const char submit[]="nq32_counts = nq32_submit(nq32_plan)\nprint('NQ32_COUNTS', nq32_counts[0], nq32_counts[1])\n";
 require(submit,sizeof(submit)-1);
 configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
 end(1);
}
void __assert_func(const char *file,int line,const char *func,const char *expr){
 (void)file;(void)func;(void)expr;mp_fail(0x4000u|((unsigned)line&0xfffu));for(;;){}
}
