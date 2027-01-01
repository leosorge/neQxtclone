#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "FreeRTOS.h"
#include "task.h"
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
static unsigned output_len;
static int console_active;
extern void uart_write(const char*,size_t);
extern void uart_console(void);
extern void neqxt_bind_api(void);
extern void v217_bind(void);
extern void v217_test_enable(int);
#include "scripts.h"
static uint32_t returned;
void gc_collect(void) {
    gc_collect_start();
    gc_helper_collect_regs_and_stack();
    gc_collect_end();
}
void nlr_jump_fail(void *val) { (void)val; mp_fail(0x301); for(;;){} }
mp_uint_t mp_hal_stdout_tx_strn(const char *s, size_t n) {
    if(console_active)uart_write(s,n);
    output_len+=n;return n;
}
void mp_hal_stdout_tx_str(const char *s) { mp_hal_stdout_tx_strn(s,strlen(s)); }
void mp_hal_stdout_tx_strn_cooked(const char *s,size_t n) {mp_hal_stdout_tx_strn(s,n);}
int mp_hal_stdin_rx_chr(void) { return -1; }
/* Limited, simulation-only API: no raw MMIO or RF/laser arm from Python. */
static mp_obj_t read_dc(mp_obj_t idx) {
    mp_int_t i=mp_obj_get_int(idx);
    if(i<0||i>=48) mp_raise_ValueError(MP_ERROR_TEXT("DC index"));
    return mp_obj_new_int(MM(0x2200+4*i));
}
static MP_DEFINE_CONST_FUN_OBJ_1(read_dc_obj,read_dc);
static mp_obj_t delay_ticks(mp_obj_t n) {
    mp_int_t ticks=mp_obj_get_int(n);
    if(ticks<1||ticks>20) mp_raise_ValueError(MP_ERROR_TEXT("delay range"));
    vTaskDelay((TickType_t)ticks);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(delay_obj,delay_ticks);
static mp_obj_t result(mp_obj_t n) {returned=mp_obj_get_int(n);return mp_const_none;}
static MP_DEFINE_CONST_FUN_OBJ_1(result_obj,result);
/* Runtime source parsing and execution, not a hard-coded C equivalent. */
static const char script[]=
 "import gc\n"
 "def calculate():\n"
 "    values = [read_dc(i) for i in range(48)]\n"
 "    total = sum(values)\n"
 "    gc.collect()\n"
 "    assert values[0] == 40000 and values[47] == 40047\n"
 "    try:\n"
 "        read_dc(48)\n"
 "    except ValueError:\n"
 "        pass\n"
 "    else:\n"
 "        raise ValueError('bounds check failed')\n"
 "    delay_ticks(2)\n"
 "    return total\n"
 "result(calculate())\n"
 "print('MicroPython running on Ibex')\n";
static void execute(const char *src, size_t length) {
    nlr_buf_t nlr;
    if(nlr_push(&nlr)==0) {
        mp_lexer_t *lex=mp_lexer_new_from_str_len(qstr_from_str("<v213>"),src,length,0);
        qstr source=lex->source_name;
        mp_parse_tree_t tree=mp_parse(lex,MP_PARSE_FILE_INPUT);
        mp_obj_t fun=mp_compile(&tree,source,false);
        mp_call_function_0(fun);
        nlr_pop();
    } else {if(console_active)mp_obj_print_exception(&mp_plat_print,MP_OBJ_FROM_PTR(nlr.ret_val));mp_fail(0x303);}
}
void micropython_task(void *arg) {
    (void)arg;
    while(!legacy_complete()) vTaskDelay(1);
    MAIL=0x21200003;
    mp_stack_set_top(mp_stack+4096);
    mp_stack_set_limit(sizeof(mp_stack)-512);
    gc_init(heap,heap+sizeof(heap));
    mp_init();
    mp_store_global(qstr_from_str("read_dc"),MP_OBJ_FROM_PTR(&read_dc_obj));
    mp_store_global(qstr_from_str("delay_ticks"),MP_OBJ_FROM_PTR(&delay_obj));
    mp_store_global(qstr_from_str("result"),MP_OBJ_FROM_PTR(&result_obj));
    TickType_t before=xTaskGetTickCount();
    execute(script,sizeof(script)-1);
    configASSERT(returned==1921128u);
    configASSERT(output_len>0);
    configASSERT(xTaskGetTickCount()-before>=2);
    configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
    neqxt_bind_api();
    configASSERT(!MM(4)&&MM(8)&&!MM(12));
    MM(4)=1; /* simulation harness only; never exposed as a Python API. */
    MAIL=0x21300001;
    execute(demo_src,sizeof(demo_src)-1);
    configASSERT(returned==213 && MM(0x8020)==10 && !MM(0x801c));
    MM(0x3000)=0; MM(0x4000)=0;
    execute(quantum_src,sizeof(quantum_src)-1);
    execute(calibration_src,sizeof(calibration_src)-1);
    execute(backend_src,sizeof(backend_src)-1);
    execute(fixture_src,sizeof(fixture_src)-1);
    v217_bind();
    gc_collect();
    v217_test_enable(1);
    execute(btest_src,sizeof(btest_src)-1);
    v217_test_enable(0);
    configASSERT(returned==217 && MM(0x8020)==149 && !MM(0x801c));
    MAIL=0x21300002; /* C++ harness drops interlock. */
    vTaskDelay(1);
    execute(fault_src,sizeof(fault_src)-1);
    configASSERT(returned==214 && MM(12) && !MM(4));
    configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
    MAIL=0x21500001;
    gc_collect();
    execute(qtest_src,sizeof(qtest_src)-1);
    configASSERT(returned==215 && MM(12) && !MM(4));
    configASSERT(MM(0x8020)==149 && !MM(0x801c));
    configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
    console_active=1;
    MAIL=0x21400001;
    /* Execute the two actual downloadable source files with the controller
     * disarmed. UART transcript is decoded independently by Verilator. */
    gc_collect();
    execute(exercise_src,sizeof(exercise_src)-1);
    gc_collect();
    execute(exercise_neqxt_src,sizeof(exercise_neqxt_src)-1);
    execute(exercise_test_src,sizeof(exercise_test_src)-1);
    configASSERT(returned==2171 && MM(0x8020)==149 && !MM(0x801c) && MM(12) && !MM(4));
    configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
    MAIL=0x217b0001;
    uart_console();
    mp_fail(0x314);
}
/* Picolibc assert routes to simulated fail mailbox, not nonexistent stderr. */
void __assert_func(const char *file, int line, const char *func, const char *expr) {
    (void)file; (void)func; (void)expr; mp_fail(0x4000u|((unsigned)line&0xfffu)); for(;;){}
}
