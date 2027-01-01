#include "Vneqxt_soc_v281.h"
#include "verilated.h"
#include <iostream>
int main(int argc,char **argv){
  Verilated::commandArgs(argc,argv);
  Vneqxt_soc_v281 top;
  auto tick=[&](unsigned n){top.clk=0;top.spad_pulse=(n&1);top.eval();top.clk=1;top.eval();};
  top.rst=0;top.clk=0;top.interlock_ok=1;top.irq_external=0;
  top.rf_monitor=0x12345678;top.eval();
  top.rst=1;top.eval();
  for(unsigned n=0;n<8;n++) tick(n);
  top.rst=0;
  bool saw_rf=false,saw_oven=false,saw_laser=false,saw_spad=false;
  for(unsigned n=0;n<100000;n++){
    if(top.sim_mailbox==0x1234) top.irq_external=1;
    if(top.sim_mailbox==0x1235) top.irq_external=0;
    tick(n);
    if(n<32 || top.cpu_fault) std::cerr<<"trace "<<std::dec<<n<<" flags="<<unsigned(top.dbg_flags)<<" addr="<<std::hex<<top.dbg_i_addr<<" data="<<top.dbg_i_data<<" pc="<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" csr="<<top.dbg_csr<<std::dec<<"\n";
    saw_rf|=top.rf_enable;saw_oven|=top.oven_enable;saw_laser|=(top.laser_mask==0xfff);saw_spad|=top.spad_gate;
    if(top.cpu_fault || top.sim_mailbox==0xdeadbeef){
      std::cerr<<"FAIL firmware or CPU fault at cycle "<<n<<" errors="<<top.errors<<"\n";return 1;
    }
    if(top.sim_mailbox==0x600dcafe){
      bool pass=saw_rf&&saw_oven&&saw_laser&&saw_spad&&top.dc0==40000&&top.errors==2&&top.sim_mailbox==0x600dcafe&&!top.irq_timer&&!top.irq_software&&!top.irq_external&&
                !top.rf_enable&&!top.oven_enable&&!top.laser_mask&&!top.spad_gate;
      std::cout<<(pass?"PASS":"FAIL")<<" real Ibex firmware including 4 synchronous traps and 3 machine IRQs; cycles="<<n<<
        " Wishbone transactions="<<top.transactions<<" bus errors="<<top.errors<<"\n";
      top.final();return pass?0:1;
    }
  }
  std::cerr<<"FAIL timeout; transactions="<<top.transactions<<" errors="<<top.errors<<"\n";
  top.final();return 1;
}
