#ifndef NQ_SERVICE_H
#define NQ_SERVICE_H
#include "FreeRTOS.h"
#include "queue.h"
#include "driver.h"
/* Queue by value. Reply queue belongs to the calling task and must live
 * until its response. One in-flight request per reply queue. */
enum nq_operation {NQ_DC,NQ_DDS_INIT,NQ_DDS_PROFILE,NQ_ADC,NQ_SPAD};
typedef struct {
 enum nq_operation op;
 QueueHandle_t reply;
 uint32_t a,b;
 uint16_t phase,amp,dc[48];
} nq_request;
typedef struct {int rc;uint32_t count;uint16_t adc[8];} nq_response;
void nq_service_init(void);
void nq_service_task(void *arg);
int nq_service_send(const nq_request *request,TickType_t wait);
#endif
