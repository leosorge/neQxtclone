#include "Vneqxt_soc_v225b.h"
#include "verilated.h"
#include <iostream>
int main(int argc,char **argv){
  Verilated::commandArgs(argc,argv); Vneqxt_soc_v225b top;
  auto tick=[&](unsigned n){top.clk=0;top.ttl_in=14|((n/8)&1);top.eval();top.clk=1;top.eval();};
  top.clk=0; top.rst=0; top.interlock_ok=1;top.irq_external=0;
  top.uart_rx=1;top.dc_configured=1;top.dds_configured=0;top.sampler_configured=1;
  top.oven_configured=1;top.urukul_rev9=0;top.dds_miso=0;top.adc_miso=1;
  // Explicit reset edge: asynchronous Ibex CSR reset is essential in Verilator.
  top.eval();top.rst=1;top.eval();for(unsigned n=0;n<12;n++)tick(n); top.rst=0;
  bool prev_cs=1,prev_ldac=1,saw_oven=false,saw_uart=false;
  unsigned frames=0,commits=0;
  for(unsigned n=0;n<6000000;n++){
    if(top.sim_mailbox==0x1234)top.irq_external=1;
    if(top.sim_mailbox==0x1235)top.irq_external=0;
    tick(n);
    if(!prev_cs&&top.dc_cs_n)frames++;
    if(prev_ldac&&!top.dc_ldac_n)commits++;
    prev_cs=top.dc_cs_n;prev_ldac=top.dc_ldac_n;
    saw_oven|=top.oven_candidate;saw_uart|=!top.uart_tx;
    if(top.rf_gate||top.laser_gate||top.ttl_out||top.cpu_fault||(top.sim_mailbox&0xffff0000)==0xdead0000||top.errors){
      std::cerr<<"FAIL cycle "<<n<<" errors="<<top.errors<<" RTIO="<<unsigned(top.rtio_errors)<<" PC="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" CSR="<<top.dbg_csr<<" mailbox="<<top.sim_mailbox<<"\n";return 1;
    }
    if(top.sim_mailbox==0x226b600d){
      bool pass=frames==16&&commits==1&&saw_uart&&!top.oven_candidate&&top.spad_count>0&&top.rtio_events==4&&!top.rtio_errors&&!top.faults;
      top.interlock_ok=0;for(unsigned i=0;i<8;i++)tick(i);
      pass&=!top.permit;top.interlock_ok=1;for(unsigned i=0;i<8;i++)tick(i);
      pass&=!top.permit;
      std::cout<<(pass?"PASS":"FAIL")<<" FreeRTOS 2 clients -> single RTIO owner on Ibex: cycles="<<n<<" SPI DC rows="<<frames<<" commits="<<commits<<" SPAD="<<top.spad_count<<" RTIO events="<<top.rtio_events<<" UART="<<saw_uart<<" interlock latched="<<!top.permit<<"\n";
      top.final();return pass?0:1;
    }
  }
  std::cerr<<"FAIL timeout PC="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" events="<<top.rtio_events<<" RTIO="<<unsigned(top.rtio_errors)<<"\n";return 1;
}
