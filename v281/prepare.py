"""Generate V2.8.1 from the successful V2.9 BRAM-compatible SoC view."""
from pathlib import Path
import runpy
runpy.run_path("v29/prepare.py")
src=Path("build/v29/neqxt_soc_v29.sv").read_text()
def replace(old,new):
    global src
    assert src.count(old)==1,old
    src=src.replace(old,new)
replace("module neqxt_soc_v29(","module neqxt_soc_v281(")
replace(" input logic clk,rst,interlock_ok,spad_pulse,",""" input logic clk,rst,interlock_ok,spad_pulse,irq_external,
 output wire irq_timer,irq_software,""")
replace(" wire transfer=cyc&&stb;",""" wire timer_selected=addr>=32'h7000 && addr<32'h7100;
 wire t_ack,t_err;
 wire [31:0] t_rdata;
 wire transfer=cyc&&stb;""")
replace("     else if(mailbox_selected)","     else if(timer_selected) begin ack=t_ack;err=t_err;rdata=t_rdata;end\n     else if(mailbox_selected)")
replace(" ibex_top #(",""" neqxt_timer timer(.clk,.rst,.cyc(cyc&&timer_selected),.stb(stb&&timer_selected),
   .we,.addr,.wdata,.sel,.ack(t_ack),.err(t_err),.rdata(t_rdata),.irq_timer,.irq_software);
 ibex_top #(""")
replace(".irq_software_i(1'b0),.irq_timer_i(1'b0),.irq_external_i(1'b0)",".irq_software_i(irq_software),.irq_timer_i(irq_timer),.irq_external_i(irq_external)")
# Expose internal diagnostics only in simulation; synthesis does not need
# cross-hierarchy references, which are not portable.
src=src.replace(" output wire [5:0] dbg_flags"," output wire [5:0] dbg_flags\n`ifndef SYNTHESIS\n ,output wire [15:0] dbg_csr\n`endif")
src=src.replace(" assign cpu_fault=", """`ifndef SYNTHESIS
 assign dbg_csr={cpu.u_ibex_core.cs_registers_i.priv_lvl_q,
   cpu.u_ibex_core.illegal_csr_insn_id,cpu.u_ibex_core.csr_access,cpu.u_ibex_core.csr_addr};
`endif
 assign cpu_fault=""")
p=Path("build/v281/neqxt_soc_v281.sv")
p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(src)
