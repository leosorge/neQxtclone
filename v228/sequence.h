#ifndef NQ_SEQUENCE_H
#define NQ_SEQUENCE_H
#include "driver.h"
#define NQ_MAX_PLAN 64
typedef struct {uint16_t kind,ion,ticks,pa,pb;} nq_step;
int nq_sequence(nq_driver *,const nq_step *,unsigned,uint32_t counts[2]);
#endif
