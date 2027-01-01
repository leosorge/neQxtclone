#include "Vneqxt_soc_v210.h"
#include "verilated.h"
#include <iostream>
#include <cstdint>
#include <string>
#include <vector>
#include <deque>
int main(int argc,char **argv){
  Verilated::commandArgs(argc,argv);
  Vneqxt_soc_v210 top;
  auto tick=[&](unsigned n){top.clk=0;top.spad_pulse=n&1;top.eval();top.clk=1;top.eval();};
  top.rst=0;top.clk=0;top.interlock_ok=1;top.irq_external=0;top.uart_rx=1;top.rf_monitor=0x12345678;top.eval();
  top.rst=1;top.eval();for(unsigned n=0;n<8;n++)tick(n);top.rst=0;
  bool rf=false,oven=false,laser=false,spad=false,spacing=true,external=false,boot=false,legacy=false,python=false,api=false,fault_test=false,api_rf=false,api_laser=false,api_oven=false;
  unsigned events=0, timer_edges=0,prev_mail=0; uint64_t prev_event=0;bool prev_irq=false;
  constexpr unsigned BIT=1085;
  std::vector<std::string> lines={
    "x = 21\r\n", "x * 2\r", "print(dc_read(0), rtio_count(), fault_status())\r",
    "rf_enable(1)\r", "1 +\r", "dc_read(48)\r", "print(99\b8)\r",
    "x = 99\x03", std::string(200,'a')+"\r",
    "print('V214_CONSOLE_OK', x + 1)\r",
    "q = QuantumProgram(12)\r", "q.h(0); q.cnot(0,1); q.measure(0)\r",
    "print(q.summary(), len(q.native()))\r", "q.run()\r",
    "print('V215_QUANTUM_OK')\r",
    "print(sequence_summary(fixture_program()))\r",
    "sim_timeline(())\r",
    "print('V217_TIMELINE_OK')\r"
  };
  std::deque<unsigned char> send;
  std::string received;
  unsigned sent=0,prompts=0,tx_start=0,rx_next=0,rx_bit=0,framing=0;
  bool tx_active=false,rx_active=false,console=false,quantum=false,bell=false;
  unsigned tx_byte=0,rx_byte=0,host_tx_bytes=0,host_rx_bytes=0;
  for(unsigned n=0;n<300000000;n++){
    if(top.sim_mailbox==0x1234) top.irq_external=1;
    if(top.sim_mailbox==0x1235){top.irq_external=0;external=true;}
    if(top.sim_mailbox==0x21300002) {top.interlock_ok=0;fault_test=true;}
    if(console && !tx_active && !send.empty()){
      tx_active=true;tx_start=n;tx_byte=send.front();send.pop_front();++host_tx_bytes;
    }
    top.uart_rx=1;
    if(tx_active){
      unsigned b=(n-tx_start)/BIT;
      if(b==0)top.uart_rx=0;
      else if(b<=8)top.uart_rx=(tx_byte>>(b-1))&1;
      else if(b>=10)tx_active=false;
    }
    tick(n);
    bell|=top.sim_mailbox==0x217b0001;
    quantum|=top.sim_mailbox==0x21500001;
    console|=top.sim_mailbox==0x21400001;
    if(console){
      if(!rx_active&&!top.uart_tx){
        rx_active=true;rx_next=n+BIT+BIT/2;rx_bit=0;rx_byte=0;
      }else if(rx_active&&n==rx_next){
        if(rx_bit<8){rx_byte|=(unsigned(top.uart_tx)<<rx_bit);++rx_bit;rx_next+=BIT;}
        else {
          if(!top.uart_tx)++framing;
          rx_active=false;++host_rx_bytes;received.push_back(char(rx_byte));
          if(received.size()>=4&&received.compare(received.size()-4,4,">>> ")==0){
            ++prompts;
            if(sent<lines.size()){for(unsigned char c:lines[sent++])send.push_back(c);}
          }
        }
      }
    }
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
      if(events>1&&events<=10&&events!=6&&top.rtio_last-prev_event!=80) spacing=false;
      prev_event=top.rtio_last;
      std::cout<<"RTIO event "<<events<<" tick="<<prev_event<<"\n";
    }
    rf|=top.rf_enable;oven|=top.oven_enable;laser|=top.laser_mask==0xfff;spad|=top.spad_gate;
    if(top.cpu_fault||(top.sim_mailbox>>16)==0xdead){
      std::cerr<<"UART partial transcript: "<<received<<"\n";
      std::cerr<<"FAIL cycle="<<n<<" pc="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" csr="<<top.dbg_csr<<" mailbox="<<top.sim_mailbox<<std::dec<<" bus errors="<<top.errors<<"\n";return 1;
    }
    if(console&&prompts==lines.size()+1&&!tx_active&&send.empty()){
      auto has=[&](const std::string &x){return received.find(x)!=std::string::npos;};
      std::cout<<"\n--- UART TRANSCRIPT ---\n"<<received<<"\n--- END UART TRANSCRIPT ---\n";
      bool uart_pass=has("neQxt V2.14")&&has("\r\n42\r\n")&&has("\r\n42500 149 1\r\n")&&has("RuntimeError")&&has("SyntaxError")&&has("ValueError")&&has("\r\n98\r\n")&&has("^C")&&has("Line discarded")&&has("\r\nV214_CONSOLE_OK 22\r\n")&&has("\r\n(12, 12, 1, 0, 1) 14\r\n")&&has("RuntimeError: no calibrated quantum backend")&&has("\r\nV215_QUANTUM_OK\r\n")&&has("\r\n(15, 139, 5, 243024)\r\n")&&has("RuntimeError: simulation executor disabled")&&has("\r\nV217_TIMELINE_OK\r\n")&&framing==0&&!top.uart_frame_error&&!top.uart_overflow;
      auto exercise_line=[&](const std::string &state,const std::string &count,const std::string &corr){
        auto pos=received.find(state+"\r\n");
        if(pos==std::string::npos)return false;
        auto end=received.find("correlazione (numeratore, denominatore): ",pos);
        if(end==std::string::npos)return false;
        end=received.find("\r\n",end);
        if(end==std::string::npos)return false;
        auto found=received.substr(pos,end+2-pos);
        return found.find("256 misure simulate: "+count+"\r\n")!=std::string::npos&&found.find("correlazione (numeratore, denominatore): "+corr+"\r\n")!=std::string::npos;
      };
      bool exercise_pass=bell&&exercise_line("Bell BASE Z","[122, 0, 0, 134]","(2, 2)")&&exercise_line("Bell BASE X","[122, 0, 0, 134]","(8, 8)")&&exercise_line("Miscela BASE Z","[122, 0, 0, 134]","(2, 2)")&&exercise_line("Miscela BASE X","[63, 59, 66, 68]","(0, 8)")&&has("PASS: Bell e miscela distinguibili in base X")&&has("BASE Z blocchi, eventi, RZ virtuali, ultimo tick\r\n(15, 139, 5, 243024)\r\n")&&has("BASE X blocchi, eventi, RZ virtuali, ultimo tick\r\n(17, 155, 7, 277080)\r\n")&&has("BELL217_TARGET_ASSERTIONS_PASS");
      bool pass=exercise_pass&&uart_pass&&quantum&&boot&&legacy&&python&&api&&fault_test&&api_rf&&api_laser&&api_oven&&external&&timer_edges>=4&&events==149&&spacing&&rf&&oven&&laser&&spad&&top.dc0==42500&&top.errors==0&&top.rtio_errors==0&&!top.rf_enable&&!top.oven_enable&&!top.laser_mask&&!top.spad_gate;
      std::cout<<(pass?"PASS":"FAIL")<<" V2.17 Bell exercise and legacy regression; cycles="<<n<<" timer IRQs="<<timer_edges<<" transactions="<<top.transactions<<" RTIO events="<<events<<" bus errors="<<top.errors<<" host TX bytes="<<host_tx_bytes<<" host RX bytes="<<host_rx_bytes<<" prompts="<<prompts<<" framing errors="<<framing<<" uart_pass="<<uart_pass<<" exercise_pass="<<exercise_pass<<"\n";
      top.final();return pass?0:1;
    }
  }
  std::cerr<<"UART partial transcript: "<<received<<" prompts="<<prompts<<" sent="<<sent<<"\n";
  std::cerr<<"FAIL timeout pc="<<std::hex<<top.dbg_pc<<" epc="<<top.dbg_exception_pc<<" mailbox="<<top.sim_mailbox<<std::dec<<" timer IRQs="<<timer_edges<<" transactions="<<top.transactions<<" events="<<events<<" bus errors="<<top.errors<<"\n";
  top.final();return 1;
}
