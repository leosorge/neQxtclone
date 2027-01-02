/* V2.11: actual FreeRTOS kernel, static tasks and queue, simulated hardware. */
#include <stdint.h>
#include <stddef.h>
#include "FreeRTOS.h"
#include "task.h"
#include "queue.h"
#include "string.h"
#include "service.h"
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define MAIL MM(0x6000)
static volatile uint32_t ticks,spins,external_hits;
static StaticTask_t client_tcb,client2_tcb,worker_tcb,background_tcb,idle_tcb;
static StackType_t client_stack[512],client2_stack[512],worker_stack[768],background_stack[256],idle_stack[configMINIMAL_STACK_SIZE];
static StaticQueue_t reply_tcb[2];
static uint8_t reply_storage[2][sizeof(nq_response)];
static QueueHandle_t replies[2];
static volatile uint32_t client2_done,legacy_done;
extern StaticTask_t mp_tcb;
extern StackType_t mp_stack[4096];
extern void micropython_task(void *);
uint32_t legacy_complete(void){return legacy_done;}

static void fail(unsigned code) {
    __asm volatile("csrci mstatus,8");
    MAIL=0xdead0000u|(code&0xffffu);
    for(;;) {}
}
void vAssertCalled(unsigned line) { fail(0x1000u|(line&0xfffu)); }
void mp_fail(unsigned code){fail(code);}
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


static nq_response call(nq_request *r,unsigned client){
 nq_response o;r->reply=replies[client];
 configASSERT(nq_service_send(r,100));
 configASSERT(xQueueReceive(r->reply,&o,2000)==pdPASS);
 return o;
}
static void client2(void *arg){
 (void)arg;
 nq_request r={0};r.op=NQ_ADC;nq_response o=call(&r,1);
 configASSERT(o.rc==NQ_OK);
 for(unsigned i=0;i<8;i++)configASSERT(o.adc[i]==65535);
 client2_done=1;
 for(;;)vTaskDelay(portMAX_DELAY);
}
static void client(void *arg){
 (void)arg;
 configASSERT(MM(0x9000)&2);MM(0x9008)=65;
 uint32_t before=spins;TickType_t start=xTaskGetTickCount();
 nq_request r={0};r.op=NQ_DC;r.a=512;
 for(unsigned i=0;i<48;i++)r.dc[i]=1000+i;
 configASSERT(call(&r,0).rc==NQ_OK);
 r.op=NQ_DDS_PROFILE;r.a=0;r.b=100000000;
 configASSERT(call(&r,0).rc==NQ_STATE); /* uninitialized DDS is not actuated */
 r.op=NQ_SPAD;r.a=3;r.b=128;
 nq_response o=call(&r,0);
 configASSERT(o.rc==NQ_OK&&o.count>0);
 r.a=12;configASSERT(call(&r,0).rc==NQ_RANGE);
 configASSERT(client2_done&&spins>before&&xTaskGetTickCount()>start&&ticks>0);
 configASSERT(MM(0x8020)==4&&MM(0x801c)==0);
 configASSERT(uxTaskGetStackHighWaterMark(NULL)>32);
 MAIL=0x1234;vTaskDelay(1);
 configASSERT(external_hits==1);
 MAIL=0x22700001;legacy_done=1;for(;;)vTaskDelay(portMAX_DELAY);
}
static void background(void *arg){(void)arg;for(;;)++spins;}
int main(void){
 nq_service_init();
 for(unsigned i=0;i<2;i++){
  replies[i]=xQueueCreateStatic(1,sizeof(nq_response),reply_storage[i],&reply_tcb[i]);
  configASSERT(replies[i]!=NULL);
 }
 configASSERT(xTaskCreateStatic(client,"client",512,NULL,3,client_stack,&client_tcb)!=NULL);
 configASSERT(xTaskCreateStatic(client2,"client2",512,NULL,3,client2_stack,&client2_tcb)!=NULL);
 configASSERT(xTaskCreateStatic(nq_service_task,"rtio",768,NULL,2,worker_stack,&worker_tcb)!=NULL);
 configASSERT(xTaskCreateStatic(background,"background",256,NULL,1,background_stack,&background_tcb)!=NULL);
 configASSERT(xTaskCreateStatic(micropython_task,"python",4096,NULL,3,mp_stack,&mp_tcb)!=NULL);
 MAIL=0x226b0001;vTaskStartScheduler();fail(5);return 1;
}
