#include "Vneqxt_soc_v225b.h"
#include "verilated.h"
#include <iostream>
#include <cstdint>
#include <array>
#include <vector>
#include <cstdlib>
using U128=unsigned __int128;
struct Profile{unsigned ch,hz,phase,amp;};
struct Pulse{unsigned mask,width;};
// Fixed independent expected trace for Bell program; no runtime firmware data.
static constexpr Pulse expected_pulses[]={{3,160},{12,168},{3,160},{12,168},{15,960},{3,160},{12,168},{12,168},{3,160},{12,160}};
static constexpr Profile expected_profiles[]={
 {0,70000000,0,1000},{1,70001000,49152,1000},
 {2,70020000,0,1010},{3,70021000,49280,1010},
 {0,70000000,0,1000},{1,70001000,16384,1000},
 {2,70020000,0,1010},{3,70021000,16512,1010},
 {0,69999000,0,1128},{1,70001000,0,1128},{2,70019000,32896,1128},{3,70021000,32896,1128},
 {0,70000000,0,1000},{1,70001000,49152,1000},
 {2,70020000,0,1010},{3,70021000,49280,1010},
 {2,70020000,0,1010},{3,70021000,128,1010},
 {0,62000000,0,1000},{1,63000000,0,1000},
 {2,62000000,0,1000},{3,63000000,0,1000}};
struct Spi {
 unsigned cs=0,board=0,sel=0,bits=0,idx=0,profiles=0,verified=0,cfg=0,attframes=0;
 uint32_t atten[4]={0xffffffff,0xffffffff,0xffffffff,0xffffffff};
 unsigned cfr1[4]={},cfr2[4]={},pfd[4]={},pll[4]={},zero[4]={};
 unsigned prev_clk=0,prev_update=0,updates=0;
 U128 rx=0;
 void check(bool b,const char *msg){if(!b){std::cerr<<"FAIL SPI "<<msg<<" board="<<board<<" sel="<<sel<<" bits="<<bits<<" idx="<<idx<<" profiles="<<profiles<<" rxlo="<<std::hex<<(uint64_t)rx<<std::dec<<"\n";std::exit(1);}}
 void finish(unsigned rev){
  unsigned ch=sel>=4?sel-4:0;unsigned bit=1u<<ch;unsigned length=(rev&(1u<<board))?52:24;
  if(sel==1){check(bits==length&&(rx&15)==0,"CPLD width/switch");if(length==52)check(((rx>>47)&15)==15,"rev9 attenuator enable");cfg++;}
  else if(sel==2){check(bits==32||bits==64,"ATT length");atten[board]=(uint32_t)rx;attframes++;}
  else if(sel>=4&&bits==40){
   unsigned op=(unsigned)(rx>>32);uint32_t d=(uint32_t)rx;
   if(op==0){check(d==2,"CFR1");cfr1[board]|=bit;}
   else if(op==1){check(d==0x01010020&&(cfr1[board]&bit),"CFR2");cfr2[board]|=bit;}
   else if(op==2){check(cfr2[board]&bit,"CFR3 order");if(d==0x0d3fc550)pfd[board]|=bit;else{check(d==0x0d3fc150&&(pfd[board]&bit),"CFR3 PLL");pll[board]|=bit;}}
   else check(op==0x83&&(cfr1[board]&bit),"AUX order");
  }else if(sel>=4&&bits==72){
   unsigned op=(unsigned)(rx>>64);uint64_t d=(uint64_t)rx;
   if(op==0x0e&&d==0)zero[board]|=bit;
   else if(op==0x8e){check(zero[board]&bit,"profile readback order");verified++;}
   else{
     check(op==0x0e&&verified==16&&profiles<sizeof(expected_profiles)/sizeof(expected_profiles[0]),"unexpected profile");
     auto p=expected_profiles[profiles++];uint32_t ftw=(uint64_t(p.hz)<<32)/1000000000;
     uint64_t expected=(uint64_t(p.amp>>2)<<48)|(uint64_t(p.phase)<<32)|ftw;
     check(board==1&&ch==p.ch&&d==expected,"runtime profile payload");
   }
  }else check(false,"unknown transaction");
 }
 void drive(Vneqxt_soc_v225b &t){
  unsigned v=0;
  if(cs){
   unsigned len=(t.urukul_rev9&(1u<<board))?52:24;
   unsigned status=((len==52?9:8)<<16)|(pll[board]<<8);
   if(sel==1&&idx>=len-24&&idx<len)v=(status>>(len-1-idx))&1;
   if(sel==2&&idx<32)v=(atten[board]>>(31-idx))&1;
   if(sel>=4&&idx>=32&&idx<40&&(rx>>(idx-8))==0x83)v=idx!=32;
  }
  t.dds_miso=v<<board;
 }
 void observe(Vneqxt_soc_v225b &t){
  unsigned x=t.dds_cs,clk=t.dds_sclk;
  if(x!=cs){
   if(cs){check(x==0,"CS overlap");finish(t.urukul_rev9);}
   if(x){for(unsigned b=0;b<4;b++)if((x>>(3*b))&7){board=b;sel=(x>>(3*b))&7;}
     check(x==(sel<<(3*board)),"one chip select");bits=idx=0;rx=0;}
   cs=x;
  }
  if(cs&&((clk&~prev_clk)&(1u<<board))){rx=(rx<<1)|((t.dds_mosi>>board)&1);bits++;}
  if(cs&&((prev_clk&~clk)&(1u<<board)))idx++;
  prev_clk=clk;
  unsigned up=t.dds_update;
  if(up&~prev_update)updates++;
  prev_update=up;
 }
};
int main(int argc,char **argv){
 Verilated::commandArgs(argc,argv); Vneqxt_soc_v225b top;Spi spi;
 auto tick=[&](unsigned n){top.clk=0;top.ttl_in=14|((n/8)&1);spi.drive(top);top.eval();top.clk=1;top.eval();if(!top.rst)spi.observe(top);};
 top.clk=0;top.rst=0;top.interlock_ok=1;top.irq_external=0;
 top.uart_rx=1;top.dc_configured=1;top.dds_configured=1;top.sampler_configured=1;top.oven_configured=1;top.urukul_rev9=10;top.adc_miso=1;top.dds_miso=0;
 top.eval();top.rst=1;top.eval();for(unsigned n=0;n<12;n++)tick(n);top.rst=0;
 bool prev_cs=1,prev_ldac=1,saw_uart=false;unsigned frames=0,commits=0,pulses=0,prev_mask=0;uint32_t prev_mail=0;uint64_t on=0;
 for(unsigned n=0;n<240000000;n++){
  if(top.sim_mailbox==0x22800002)top.interlock_ok=0;
  if(top.sim_mailbox==0x1234)top.irq_external=1;
  if(top.sim_mailbox==0x1235)top.irq_external=0;
  tick(n);
  if(top.sim_mailbox!=prev_mail){prev_mail=top.sim_mailbox;std::cout<<"MAIL "<<std::hex<<prev_mail<<std::dec<<" cycle "<<n<<" events "<<top.rtio_events<<"\n";}
  if(!prev_cs&&top.dc_cs_n)frames++;
  if(prev_ldac&&!top.dc_ldac_n)commits++;
  prev_cs=top.dc_cs_n;prev_ldac=top.dc_ldac_n;saw_uart|=!top.uart_tx;
  unsigned mask=top.laser_candidate;
  if(mask!=prev_mask){
   if(mask){
    if(prev_mask||pulses>=10||mask!=expected_pulses[pulses].mask){std::cerr<<"FAIL mask "<<mask<<" pulse "<<pulses<<"\n";return 1;}
    on=top.rtio_now;
   }else{
    auto width=top.rtio_now-on;
    if(width!=expected_pulses[pulses].width){std::cerr<<"FAIL width "<<width<<" pulse "<<pulses<<"\n";return 1;}
    std::cout<<"Pulse "<<pulses<<" mask="<<prev_mask<<" width="<<width<<"\n";pulses++;
   }
   prev_mask=mask;
  }
  if(top.rf_gate||top.laser_gate||top.ttl_out||top.cpu_fault||(top.sim_mailbox&0xffff0000)==0xdead0000||top.errors||top.rtio_errors){
    std::cerr<<"FAIL cycle "<<n<<" errors="<<top.errors<<" RTIO="<<unsigned(top.rtio_errors)<<" PC="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" mailbox="<<top.sim_mailbox<<" events="<<std::dec<<top.rtio_events<<" faults="<<unsigned(top.faults)<<"\n";return 1;}
  if(top.sim_mailbox==0x2280600d){
   bool pass=frames==32&&commits==2&&spi.verified==16&&spi.profiles==22&&pulses==10&&!mask&&saw_uart&&!top.oven_candidate&&top.spad_count==8&&top.rtio_events==78&&!top.permit;
   top.interlock_ok=1;for(unsigned i=0;i<8;i++)tick(i);pass&=!top.permit;
   std::cout<<(pass?"PASS":"FAIL")<<" V2.28 OpenQASM Bell -> MicroPython -> FreeRTOS -> Ibex RTIO: cycles="<<n<<" DDS verified="<<spi.verified<<" profiles="<<spi.profiles<<" pulses="<<pulses<<" events="<<top.rtio_events<<" SPAD="<<top.spad_count<<" DC rows="<<frames<<" LDAC="<<commits<<" interlock="<<!top.permit<<"\n";
   top.final();return pass?0:1;
  }
 }
 std::cerr<<"FAIL timeout PC="<<std::hex<<top.dbg_pc<<" mailbox="<<top.sim_mailbox<<" events="<<std::dec<<top.rtio_events<<" profiles="<<spi.profiles<<" pulses="<<pulses<<"\n";return 1;
}
