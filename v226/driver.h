#ifndef NEQXT_DRIVER_H
#define NEQXT_DRIVER_H
#include <stdint.h>
/* Single-owner driver. An RTOS task or external lock must own the complete call.
 * No concurrent producers and no interrupts touching staging/RTIO registers. */
typedef struct {
    void *ctx;
    uint32_t (*read)(void *,uint32_t);
    void (*write)(void *,uint32_t,uint32_t);
    void (*yield)(void *);
    uint32_t polls;
    uint8_t faulted;
} nq_driver;
enum {NQ_OK=0,NQ_RANGE=-1,NQ_TIMEOUT=-2,NQ_FAULT=-3,NQ_STATE=-4};
int nq_dc(nq_driver *,const uint16_t code[48],uint32_t delay);
int nq_dds_init(nq_driver *,unsigned board);
int nq_dds_profile(nq_driver *,unsigned ch,uint32_t hz,uint16_t phase,uint16_t amp);
int nq_adc(nq_driver *,uint16_t out[8]);
int nq_spad(nq_driver *,unsigned ion,uint32_t window,uint32_t *count);
#endif
