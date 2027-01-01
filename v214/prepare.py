from pathlib import Path
import runpy
runpy.run_path("v212/prepare.py")
s=Path("build/v212/neqxt_soc_v210.sv").read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub(" input logic clk,rst,interlock_ok,spad_pulse,irq_external,",""" input logic clk,rst,interlock_ok,spad_pulse,irq_external,
 input logic uart_rx,
 output wire uart_tx,uart_frame_error,uart_overflow,""")
sub(" wire t_ack,t_err;",""" wire t_ack,t_err;
 wire uart_selected=addr>=32'h9000 && addr<32'h9100;
 wire u_ack,u_err;
 wire [31:0] u_rdata;""")
sub("     else if(timer_selected)","     else if(uart_selected) begin ack=u_ack;err=u_err;rdata=u_rdata;end\n     else if(timer_selected)")
sub(" neqxt_timer timer(",""" neqxt_uart uart(.clk,.rst,.cyc(cyc&&uart_selected),.stb(stb&&uart_selected),
    .we,.addr,.wdata,.sel,.uart_rx,.uart_tx,.ack(u_ack),.err(u_err),.rdata(u_rdata),
    .framing_error(uart_frame_error),.rx_overflow(uart_overflow));
 neqxt_timer timer(""")
Path("build/v214").mkdir(parents=True,exist_ok=True)
Path("build/v214/neqxt_soc_v210.sv").write_text(s)
