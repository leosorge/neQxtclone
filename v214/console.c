/* A compact single-line REPL, not the upstream raw/paste REPL.
 * Runs on the sole MicroPython task. No arm/raw MMIO commands. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "FreeRTOS.h"
#include "task.h"
#include "py/runtime.h"
#include "py/compile.h"
#include "py/lexer.h"
#include "py/nlr.h"
#include "py/mpprint.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define UART_STATUS MM(0x9000)
#define UART_RX MM(0x9004)
#define UART_TX MM(0x9008)
#define UART_CLEAR MM(0x900c)
static void putc_uart(unsigned char c) {
    while(!(UART_STATUS&2)) {}
    UART_TX=c;
}
void uart_write(const char *s,size_t n) {
    for(size_t i=0;i<n;i++) {
        if(s[i]=='\n')putc_uart('\r');
        putc_uart((unsigned char)s[i]);
    }
}
static void say(const char *s) {uart_write(s,strlen(s));}
static int getc_uart(void) {
    for(;;) {
        uint32_t st=UART_STATUS;
        if(st&12) {UART_CLEAR=1;return -1;}
        if(st&1)return (int)UART_RX;
        vTaskDelay(1);
    }
}
static void eval_line(const char *src,size_t len) {
    nlr_buf_t nlr;
    if(nlr_push(&nlr)==0) {
        mp_lexer_t *lex=mp_lexer_new_from_str_len(qstr_from_str("<uart>"),src,len,0);
        qstr name=lex->source_name;
        mp_parse_tree_t tree=mp_parse(lex,MP_PARSE_SINGLE_INPUT);
        mp_obj_t fun=mp_compile(&tree,name,true);
        mp_call_function_0(fun);
        nlr_pop();
    } else {
        mp_obj_print_exception(&mp_plat_print,MP_OBJ_FROM_PTR(nlr.ret_val));
    }
}
void uart_console(void) {
    char line[192];
    int skip_lf=0;
    UART_CLEAR=1;
    say("neQxt V2.14 | MicroPython 1.26.1 | Ibex + FreeRTOS\n");
    say("Single-line console; simulated controller remains disarmed.\n");
    for(;;) {
        size_t used=0;int discard=0;
        say(">>> ");
        for(;;) {
            int c=getc_uart();
            if(c<0){discard=1;say("\nUART error; line discarded\n");continue;}
            if(skip_lf){skip_lf=0;if(c=='\n')continue;}
            if(c==3){say("^C\n");break;}
            if(c=='\r'||c=='\n') {
                skip_lf=c=='\r';say("\n");
                if(discard)say("Line discarded\n");
                else if(used)eval_line(line,used);
                break;
            }
            if(discard)continue;
            if(c==8||c==127) {if(used){--used;say("\b \b");}continue;}
            if(c>=32&&c<=126) {
                if(used==sizeof(line)-1){discard=1;continue;}
                line[used++]=(char)c;putc_uart((unsigned char)c);
            }
        }
        configASSERT(uxTaskGetStackHighWaterMark(NULL)>128);
    }
}
