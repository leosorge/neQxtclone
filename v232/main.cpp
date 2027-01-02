#include "Vneqxt_soc_v225b.h"
#include "verilated.h"
#include <iostream>
#include <cstdint>
#include <array>
#include <vector>
#include <cstdlib>
#include <fstream>
#include <string>
using U128=unsigned __int128;
struct Spi {
 unsigned cs=0,board=0,sel=0,bits=0,idx=0,profiles=0,verified=0,cfg=0,attframes=0;
 uint32_t atten[4]={0xffffffff,0xffffffff,0xffffffff,0xffffffff};
 unsigned cfr1[4]={},cfr2[4]={},pfd[4]={},pll[4]={},zero[4]={};
 unsigned prev_clk=0,prev_update=0,updates=0;
 std::ofstream profile_log{"profiles.tsv"};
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
     check(op==0x0e&&verified==16,"unexpected profile");
     check(board==1&&ch<4,"unexpected target");
     profile_log<<board<<"\t"<<ch<<"\t"<<std::hex<<d<<std::dec<<"\n";
     profiles++;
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
// Observe actual serial output (8N1), not guest-side print interception.
struct Uart {
 std::ofstream out{"uart.txt"}; unsigned prev=1,bit=0,data=0;uint64_t sample=0;bool busy=false;bool error=false;
 void observe(unsigned value,uint64_t n){
  constexpr unsigned div=(125000000+115200/2)/115200;
  if(!busy && prev && !value){busy=true;bit=0;data=0;sample=n+div/2;}
  if(busy && n==sample){
   if(bit==0){if(value){busy=false;error=true;}}
   else if(bit<=8)data|=value<<(bit-1);
   else{if(!value)error=true;else out.put((char)data);busy=false;}
   bit++;sample+=div;
  }
  prev=value;
 }
};
int main(int argc,char **argv){
 Verilated::commandArgs(argc,argv); Vneqxt_soc_v225b top;Spi spi;Uart uart;
 std::ofstream pulses_out("pulses.tsv"),mail_out("mail.tsv"),summary("summary.tsv");
 uint64_t limit=argc>1?std::strtoull(argv[1],nullptr,10):240000000;
 if(!limit||limit>240000000)return 2;
 auto tick=[&](uint64_t n){top.clk=0;top.ttl_in=14|((n/8)&1);spi.drive(top);top.eval();top.clk=1;top.eval();if(!top.rst){spi.observe(top);uart.observe(top.uart_tx,n);}};
 top.clk=0;top.rst=0;top.interlock_ok=1;top.irq_external=0;
 top.uart_rx=1;top.dc_configured=1;top.dds_configured=1;top.sampler_configured=1;top.oven_configured=1;top.urukul_rev9=10;top.adc_miso=1;top.dds_miso=0;
 top.eval();top.rst=1;top.eval();for(unsigned n=0;n<12;n++)tick(n);top.rst=0;
 bool prev_cs=1,prev_ldac=1;unsigned frames=0,commits=0,pulses=0,prev_mask=0;uint32_t prev_mail=0;uint64_t on=0;
 auto report=[&](const char* status,uint64_t n){
   summary<<"status\t"<<status<<"\ncycles\t"<<n<<"\nprofiles\t"<<spi.profiles<<"\nverified\t"<<spi.verified<<"\npulses\t"<<pulses<<"\nevents\t"<<top.rtio_events<<"\nspad\t"<<top.spad_count<<"\ndc_rows\t"<<frames<<"\nldac\t"<<commits<<"\ninterlock_latched\t"<<!top.permit<<"\nuart_error\t"<<uart.error<<"\nmailbox\t"<<std::hex<<top.sim_mailbox<<std::dec<<"\n";
   std::cout<<status<<" V2.32 cycles="<<n<<" profiles="<<spi.profiles<<" pulses="<<pulses<<" events="<<top.rtio_events<<" DDS verified="<<spi.verified<<" SPAD="<<top.spad_count<<" interlock="<<!top.permit<<"\n";
 };
 for(uint64_t n=0;n<limit;n++){
  if(top.sim_mailbox==0x23200002)top.interlock_ok=0;
  if(top.sim_mailbox==0x1234)top.irq_external=1;
  if(top.sim_mailbox==0x1235)top.irq_external=0;
  tick(n);
  if(top.sim_mailbox!=prev_mail){prev_mail=top.sim_mailbox;mail_out<<std::hex<<prev_mail<<std::dec<<"\t"<<n<<"\t"<<top.rtio_events<<"\n";}
  if(!prev_cs&&top.dc_cs_n)frames++;
  if(prev_ldac&&!top.dc_ldac_n)commits++;
  prev_cs=top.dc_cs_n;prev_ldac=top.dc_ldac_n;
  unsigned mask=top.laser_candidate;
  if(mask!=prev_mask){
   if(mask){if(prev_mask){report("FAIL_MASK",n);return 1;}on=top.rtio_now;}
   else{pulses_out<<prev_mask<<"\t"<<on<<"\t"<<top.rtio_now-on<<"\n";pulses++;}
   prev_mask=mask;
  }
  if(top.rf_gate||top.laser_gate||top.ttl_out||top.oven_candidate||top.cpu_fault||(top.sim_mailbox&0xffff0000)==0xdead0000||top.errors||top.rtio_errors||uart.error){
    std::cerr<<"FAIL cycle "<<n<<" errors="<<top.errors<<" RTIO="<<unsigned(top.rtio_errors)<<" PC="<<std::hex<<top.dbg_pc<<" mailbox="<<top.sim_mailbox<<std::dec<<"\n";report("FAIL_FAULT",n);return 1;}
  if(top.sim_mailbox==0x2320600d||top.sim_mailbox==0x2320bad0){
   bool accepted=top.sim_mailbox==0x2320600d;
   bool ok=frames==16&&commits==1&&!mask&&!top.permit&&!uart.busy;
   if(accepted)ok&=spi.verified==16&&spi.profiles>0&&pulses>0;
   else ok&=spi.verified==0&&spi.profiles==0&&pulses==0&&top.rtio_events==4;
   top.interlock_ok=1;for(unsigned i=0;i<8;i++)tick(n+i+1);ok&=!top.permit;
   report(!ok?"FAIL_FINAL":accepted?"PASS":"REJECT",n);top.final();return ok?0:1;
  }
 }
 report("TIMEOUT",limit);return 3;
}
