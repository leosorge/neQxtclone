/* V2.11: actual FreeRTOS kernel, static tasks and queue, simulated hardware. */
#include <stdint.h>
#include <stddef.h>
#include "FreeRTOS.h"
#include "task.h"
#include "queue.h"
#include "string.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define MAIL MM(0x6000)
static volatile uint32_t ticks, spins, external_hits, completed, legacy_pass;
extern void micropython_task(void *);
extern StaticTask_t mp_tcb;
extern StackType_t mp_stack[4096];
static StaticTask_t control_tcb, readout_tcb, background_tcb, idle_tcb;
static StackType_t control_stack[384], readout_stack[384], background_stack[256], idle_stack[configMINIMAL_STACK_SIZE];
static StaticQueue_t queue_tcb;
static uint8_t queue_storage[2*sizeof(uint32_t)];
static QueueHandle_t jobs;

static void fail(unsigned code) {
    __asm volatile("csrci mstatus,8");
    MM(4)=0;
    MAIL=0xdead0000u|(code&0xffffu);
    for(;;) {}
}
void vAssertCalled(unsigned line) { fail(0x1000u|(line&0xfffu)); }
void abort(void) { fail(2); for(;;) {} }
void vApplicationStackOverflowHook(TaskHandle_t h, char *name) { (void)h;(void)name;fail(3); }
void vApplicationTickHook(void) { ++ticks; }
void vApplicationGetIdleTaskMemory(StaticTask_t **t, StackType_t **s, configSTACK_DEPTH_TYPE *n) {
    *t=&idle_tcb;*s=idle_stack;*n=configMINIMAL_STACK_SIZE;
}
void freertos_risc_v_application_exception_handler(void) {
    uint32_t cause; __asm volatile("csrr %0,mcause":"=r"(cause)); fail(0x200u+cause);
}
void freertos_risc_v_application_interrupt_handler(void) {
    uint32_t cause; __asm volatile("csrr %0,mcause":"=r"(cause));
    if(cause!=0x8000000bU) fail(4);
    ++external_hits;
    MAIL=0x1235;
}
void *memset(void *d,int c,size_t n) { unsigned char *p=d; while(n--) *p++=(unsigned char)c;return d; }
void *memcpy(void *d,const void *s,size_t n) { unsigned char *p=d;const unsigned char *q=s;while(n--) *p++=*q++;return d; }
void *memmove(void *d,const void *s,size_t n) { unsigned char *p=d;const unsigned char *q=s;if((uintptr_t)p<(uintptr_t)q) return memcpy(d,s,n);while(n--) p[n]=q[n];return d; }
int memcmp(const void *d,const void *s,size_t n) { const unsigned char *p=d,*q=s;while(n--) {if(*p!=*q)return (int)*p-(int)*q;++p;++q;}return 0; }
size_t strlen(const char *p) {const char *q=p;while(*q)++q;return q-p;}

static void submit(uint32_t ts,uint32_t addr,uint32_t data) {
    MM(0x8008)=ts; MM(0x800c)=0; MM(0x8010)=addr; MM(0x8014)=data; MM(0x8018)=1;
}
static void control(void *arg) {
    (void)arg;
    uint32_t id;
    __asm volatile("lw %0,0(zero)" : "=r"(id) :: "memory");
    configASSERT(id==0x270);
    MM(4)=1; MM(0x1000)=1;
    for(unsigned i=0;i<48;i++) MM(0x2100+4*i)=40000+i;
    MM(0x2000)=1;
    for(unsigned i=0;i<48;i++) configASSERT(MM(0x2200+4*i)==40000+i);
    MM(0x31b0)=80000000; MM(0x3000)=0xfff;
    MM(0x4004)=12000; MM(0x4000)=1;
    MM(0x5004)=8; MM(0x5008)=3; MM(0x5014)=11;
    uint32_t ts=MM(0x8000)+2048;
    submit(ts,0x1000,0); submit(ts+80,0x2000,1);
    submit(ts+160,0x3000,0); submit(ts+240,0x4000,0); submit(ts+320,0x5000,1);
    uint32_t msg=11;
    configASSERT(xQueueSend(jobs,&msg,0)==pdPASS);
    uint32_t before=spins;
    TickType_t t=xTaskGetTickCount();
    vTaskDelay(3);
    /* Background has no yield: reaching here proves timer preemption. */
    configASSERT(xTaskGetTickCount()-t>=3 && ticks>=3 && spins>before && completed==1);
    MAIL=0x1234;
    vTaskDelay(1);
    configASSERT(external_hits==1);
    configASSERT(MM(0x801c)==0 && MM(0x8020)==5);
    configASSERT(MM(0x2004)==2 && MM(0x1000)==0 && MM(0x3000)==0 && MM(0x4000)==0);
    configASSERT(uxTaskGetStackHighWaterMark(NULL)>32);
    MM(4)=0;
    MAIL=0x21200002; legacy_pass=1;
    for(;;) vTaskDelay(portMAX_DELAY);
}
static void readout(void *arg) {
    (void)arg;uint32_t m=0;
    configASSERT(xQueueReceive(jobs,&m,portMAX_DELAY)==pdPASS && m==11);
    vTaskDelay(1);
    configASSERT(MM(0x8020)==5 && (MM(0x5018)&2) && MM(0x500c)==4 && MM(0x5010)==0);
    MM(0x802c)=MM(0x8000)+1024;MM(0x8030)=0;MM(0x8034)=1;
    while(MM(0x8038)&4) {}
    configASSERT(MM(0x8038)==0 && MM(0x803c)==11 && MM(0x8040)!=0);
    completed=1;
    for(;;) vTaskDelay(portMAX_DELAY);
}
static void background(void *arg) { (void)arg; for(;;) ++spins; }
uint32_t legacy_complete(void) { return legacy_pass; }
void mp_fail(unsigned code) { fail(code); }
int main(void) {
    jobs=xQueueCreateStatic(2,sizeof(uint32_t),queue_storage,&queue_tcb);
    configASSERT(jobs!=NULL);
    configASSERT(xTaskCreateStatic(control,"control",384,NULL,3,control_stack,&control_tcb)!=NULL);
    configASSERT(xTaskCreateStatic(readout,"readout",384,NULL,2,readout_stack,&readout_tcb)!=NULL);
    configASSERT(xTaskCreateStatic(background,"background",256,NULL,1,background_stack,&background_tcb)!=NULL);
    configASSERT(xTaskCreateStatic(micropython_task,"python",4096,NULL,2,mp_stack,&mp_tcb)!=NULL);
    MAIL=0x21100001;
    vTaskStartScheduler();
    fail(5);return 1;
}
