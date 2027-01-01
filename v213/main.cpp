#include "Vneqxt_soc_v210.h"
#include "verilated.h"
#include <iostream>
#include <cstdint>
int main(int argc,char **argv){
  Verilated::commandArgs(argc,argv);
  Vneqxt_soc_v210 top;
  auto tick=[&](unsigned n){top.clk=0;top.spad_pulse=n&1;top.eval();top.clk=1;top.eval();};
  top.rst=0;top.clk=0;top.interlock_ok=1;top.irq_external=0;top.rf_monitor=0x12345678;top.eval();
  top.rst=1;top.eval();for(unsigned n=0;n<8;n++)tick(n);top.rst=0;
  bool rf=false,oven=false,laser=false,spad=false,spacing=true,external=false,boot=false,legacy=false,python=false,api=false,fault_test=false,api_rf=false,api_laser=false,api_oven=false;
  unsigned events=0, timer_edges=0,prev_mail=0; uint64_t prev_event=0;bool prev_irq=false;
  for(unsigned n=0;n<40000000;n++){
    if(top.sim_mailbox==0x1234) top.irq_external=1;
    if(top.sim_mailbox==0x1235){top.irq_external=0;external=true;}
    if(top.sim_mailbox==0x21300002) {top.interlock_ok=0;fault_test=true;}
    tick(n);
    if(top.sim_mailbox!=prev_mail){prev_mail=top.sim_mailbox;std::cout<<"MAIL "<<std::hex<<prev_mail<<std::dec<<" cycle "<<n<<"\n";}
    boot|=top.sim_mailbox==0x21100001;
    legacy|=top.sim_mailbox==0x21200002; python|=top.sim_mailbox==0x21200003; api|=top.sim_mailbox==0x21300001;
    api_rf|=api&&top.rf_enable&&top.rf_freq_hz==34000000;
    api_laser|=api&&top.laser_mask==3;
    api_oven|=api&&top.oven_enable&&top.oven_setpoint==1234;
    if(top.irq_timer&&!prev_irq) ++timer_edges;
    prev_irq=top.irq_timer;
    if(top.rtio_events!=events){
      events=top.rtio_events;
      if(events>1&&events!=6&&top.rtio_last-prev_event!=80) spacing=false;
      prev_event=top.rtio_last;
      std::cout<<"RTIO event "<<events<<" tick="<<prev_event<<"\n";
    }
    rf|=top.rf_enable;oven|=top.oven_enable;laser|=top.laser_mask==0xfff;spad|=top.spad_gate;
    if(top.cpu_fault||(top.sim_mailbox>>16)==0xdead){
      std::cerr<<"FAIL cycle="<<n<<" pc="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" csr="<<top.dbg_csr<<" mailbox="<<top.sim_mailbox<<std::dec<<" bus errors="<<top.errors<<"\n";return 1;
    }
    if(top.sim_mailbox==0x600dcafe){
      bool pass=boot&&legacy&&python&&api&&fault_test&&api_rf&&api_laser&&api_oven&&external&&timer_edges>=4&&events==10&&spacing&&rf&&oven&&laser&&spad&&top.dc0==42000&&top.errors==0&&top.rtio_errors==0&&!top.rf_enable&&!top.oven_enable&&!top.laser_mask&&!top.spad_gate;
      std::cout<<(pass?"PASS":"FAIL")<<" V2.13: five-module MicroPython API, RTIO sequences, SPAD results, interlock rejection; cycles="<<n<<" timer IRQs="<<timer_edges<<" transactions="<<top.transactions<<" RTIO events="<<events<<" bus errors="<<top.errors<<"\n";
      top.final();return pass?0:1;
    }
  }
  std::cerr<<"FAIL timeout pc="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" mailbox="<<top.sim_mailbox<<std::dec<<" timer IRQs="<<timer_edges<<" transactions="<<top.transactions<<" events="<<events<<" bus errors="<<top.errors<<"\n";
  top.final();return 1;
}
