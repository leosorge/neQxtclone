#include "service.h"
#include "task.h"
#include <stddef.h>
#define MM(a) (*(volatile uint32_t *)(uintptr_t)(a))
static StaticQueue_t req_tcb;
static uint8_t req_storage[4*sizeof(nq_request)];
static QueueHandle_t requests;
static uint32_t rd(void *ctx,uint32_t a){(void)ctx;return MM(a);}
static void wr(void *ctx,uint32_t a,uint32_t v){(void)ctx;MM(a)=v;}
static void taskwait(void *ctx){(void)ctx;vTaskDelay(1);}
void nq_service_init(void){
  requests=xQueueCreateStatic(4,sizeof(nq_request),req_storage,&req_tcb);
  configASSERT(requests!=NULL);
}
int nq_service_send(const nq_request *r,TickType_t wait){
  if(!r||!r->reply||!requests)return 0;
  return xQueueSend(requests,r,wait)==pdPASS;
}
void nq_service_task(void *arg){
  (void)arg;
  nq_driver d={NULL,rd,wr,taskwait,1000,0};
  for(;;){
    nq_request r;nq_response o={0};
    configASSERT(xQueueReceive(requests,&r,portMAX_DELAY)==pdPASS);
    switch(r.op){
    case NQ_DC:o.rc=nq_dc(&d,r.dc,r.a);break;
    case NQ_DDS_INIT:o.rc=nq_dds_init(&d,r.a);break;
    case NQ_DDS_PROFILE:o.rc=nq_dds_profile(&d,r.a,r.b,r.phase,r.amp);break;
    case NQ_ADC:o.rc=nq_adc(&d,o.adc);break;
    case NQ_SPAD:o.rc=nq_spad(&d,r.a,r.b,&o.count);break;
    case NQ_SEQUENCE:o.rc=nq_sequence(&d,r.plan,r.a,o.counts);break;
    default:o.rc=NQ_RANGE;break;
    }
    configASSERT(xQueueSend(r.reply,&o,0)==pdPASS);
  }
}
