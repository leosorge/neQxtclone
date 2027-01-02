/* Host MMIO contract fixture; not a replacement for RTL or Ibex tests. */
#include "driver.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct {uint32_t r[0x9400/4];uint64_t tick;unsigned stall,nev,writes;} fixture;
static uint32_t rd(void *ctx,uint32_t a){
 fixture *f=ctx; ++f->tick;
 if(a==0x8000)return (uint32_t)f->tick;
 if(a==0x8004)return (uint32_t)(f->tick>>32);
 return f->r[a/4];
}
static void wr(void *ctx,uint32_t a,uint32_t v){
 fixture *f=ctx;f->writes++;f->r[a/4]=v;
 if(a==0x9104)f->r[0x9108/4]|=1u<<((v>>16)&15);
 if(a!=0x8018||f->stall)return;
 f->nev++;f->r[0x8020/4]++;
 uint32_t cmd=f->r[0x8010/4],data=f->r[0x8014/4];
 switch(cmd){
 case 0x9000:f->r[0x9300/4]|=32;f->r[0x910c/4]=0;break;
 case 0x9004:f->r[0x9300/4]&=~32u;f->r[0x910c/4]=1;break;
 case 0x9030:f->r[0x9304/4]|=1u<<data;break;
 case 0x9010:f->r[0x9308/4]|=1u<<data;break;
 case 0x9014:{uint32_t p=f->r[0x9308/4]&8191;f->r[0x9308/4]=(f->r[0x9308/4]&~8191u)|(p<<16);break;}
 case 0x9020:f->r[0x9310/4]=0xabcd1234;break;
 case 0x9028:f->r[0x930c/4]=7;break;
 default:assert(0);
 }
}
int main(void){
 fixture f={0};nq_driver d={&f,rd,wr,0,100,0};
 f.r[0x9300/4]=2;f.r[0x910c/4]=1;f.tick=0xffffff00ULL;
 uint16_t dc[48],adc[8];uint32_t count;
 for(unsigned i=0;i<48;i++)dc[i]=i+1000;
 assert(nq_dc(&d,dc,512)==0&&f.nev==2&&f.r[0x800c/4]==1);
 assert(nq_dds_profile(&d,0,100000000,100,200)==NQ_STATE);
 for(unsigned i=0;i<4;i++)assert(nq_dds_init(&d,i)==0);
 assert(nq_dds_profile(&d,12,100000000,100,200)==0);
 assert(f.r[0x9204/4+24]==((200u<<16)|100));
 assert(nq_adc(&d,adc)==0&&adc[0]==0x1234&&adc[1]==0xabcd);
 assert(nq_spad(&d,3,128,&count)==0&&count==7);
 unsigned before=f.writes;
 assert(nq_spad(&d,12,128,&count)==NQ_RANGE&&f.writes==before);
 f.stall=1;
 assert(nq_spad(&d,0,128,&count)==NQ_TIMEOUT&&d.faulted);
 before=f.writes;assert(nq_spad(&d,0,128,&count)==NQ_FAULT&&f.writes==before);
 puts("PASS typed driver: 64-bit time rollover, staging, DC/DDS/ADC/SPAD, bounds, timeout and fault latch");
}
