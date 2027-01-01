#include "Vneqxt_soc_v210.h"
#include "verilated.h"
#include <iostream>
int main(int argc,char **argv){
  Verilated::commandArgs(argc,argv);
  Vneqxt_soc_v210 top;
  auto tick=[&](unsigned n){top.clk=0;top.spad_pulse=(n&1);top.eval();top.clk=1;top.eval();};
  top.rst=0;top.clk=0;top.interlock_ok=1;top.irq_external=0;
  top.rf_monitor=0x12345678;top.eval();
  top.rst=1;top.eval();
  for(unsigned n=0;n<8;n++) tick(n);
  top.rst=0;
  bool saw_rf=false,saw_oven=false,saw_laser=false,saw_spad=false;
  unsigned last_epc=0,last_irq=0; unsigned event_count=0; uint64_t prev_event=0; bool spacing_ok=true;
  for(unsigned n=0;n<100000;n++){
    if(top.sim_mailbox==0x1234) top.irq_external=1;
    if(top.sim_mailbox==0x1235) top.irq_external=0;
    tick(n);
    if(top.rtio_events!=event_count){
      event_count=top.rtio_events;
      uint64_t now=top.rtio_last;
      if(event_count>1 && now-prev_event!=80) spacing_ok=false;
      prev_event=now;
      std::cout<<"RTIO event "<<event_count<<" tick="<<now<<"\n";
    }
    unsigned irq=(top.irq_timer?1:0)|(top.irq_software?2:0)|(top.irq_external?4:0);
    bool changed=last_epc!=top.dbg_exception_pc||last_irq!=irq;
    last_epc=top.dbg_exception_pc;last_irq=irq;
    if(n<32 || top.cpu_fault || changed || (n>1100&&n<1500&&n%10==0)) std::cerr<<"trace "<<std::dec<<n<<" flags="<<unsigned(top.dbg_flags)<<" addr="<<std::hex<<top.dbg_i_addr<<" data="<<top.dbg_i_data<<" pc="<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" csr="<<top.dbg_csr<<" irq="<<irq<<std::dec<<"\n";
    saw_rf|=top.rf_enable;saw_oven|=top.oven_enable;saw_laser|=(top.laser_mask==0xfff);saw_spad|=top.spad_gate;
    if(top.cpu_fault || top.sim_mailbox==0xdeadbeef){
      std::cerr<<"FAIL firmware or CPU fault at cycle "<<n<<" errors="<<top.errors<<"\n";return 1;
    }
    if(top.sim_mailbox==0x600dcafe){
      bool pass=saw_rf&&saw_oven&&saw_laser&&saw_spad&&top.dc0==40000&&top.errors==2&&event_count==5&&spacing_ok&&top.rtio_errors==0&&top.sim_mailbox==0x600dcafe&&!top.irq_timer&&!top.irq_software&&!top.irq_external&&
                !top.rf_enable&&!top.oven_enable&&!top.laser_mask&&!top.spad_gate;
      std::cout<<(pass?"PASS":"FAIL")<<" real Ibex firmware including traps, IRQs and upstream RTIO events; cycles="<<n<<
        " Wishbone transactions="<<top.transactions<<" RTIO events="<<event_count<<" bus errors="<<top.errors<<"\n";
      top.final();return pass?0:1;
    }
  }
  std::cerr<<"FAIL timeout; transactions="<<top.transactions<<" errors="<<top.errors<<" pc="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" csr="<<top.dbg_csr<<" irq="<<last_irq<<" mailbox="<<top.sim_mailbox<<"\n";
  top.final();return 1;
}
