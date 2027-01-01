from pathlib import Path
import runpy
runpy.run_path("v281/prepare.py")
src=Path("build/v281/neqxt_soc_v281.sv").read_text()
def replace(old,new):
    global src
    assert src.count(old)==1,old
    src=src.replace(old,new)
replace("module neqxt_soc_v281(","module neqxt_soc_v210(")
replace(" output wire irq_timer,irq_software,",""" output wire irq_timer,irq_software,
 output wire [63:0] rtio_now,rtio_last,
 output wire [31:0] rtio_events,
 output wire [7:0] rtio_errors,
 output wire rtio_event_stb,""")
replace(" wire t_ack,t_err;",""" wire t_ack,t_err;
 wire rtio_selected=addr>=32'h8000 && addr<32'h8100;
 wire rt_ack,rt_err;
 wire [31:0] rt_rdata,rt_addr,rt_data;
 // Only aligned peripheral requests are allowed; SYS ARM is excluded,
 // so queued events cannot rearm after a hardware interlock.
 wire rt_allowed=rt_addr>=32'h1000 && rt_addr<32'h6000 && rt_addr[1:0]==0;
 wire rt_fire=rtio_event_stb&&rt_allowed;
 wire p_cpu_cyc=cyc&&peripheral_selected&&!rtio_event_stb;""")
replace("if(peripheral_selected) begin ack=p_ack;err=p_err;rdata=p_rdata;end","if(peripheral_selected) begin ack=p_ack&&!rtio_event_stb;err=p_err&&!rtio_event_stb;rdata=p_rdata;end")
replace("     else if(timer_selected)","     else if(rtio_selected) begin ack=rt_ack;err=rt_err;rdata=rt_rdata;end\n     else if(timer_selected)")
replace(".wb_cyc(cyc&&peripheral_selected),.wb_stb(stb&&peripheral_selected),\n   .wb_we(we),.wb_sel(sel),.wb_adr(addr),.wb_dat_w(wdata)",".wb_cyc(rt_fire||p_cpu_cyc),.wb_stb(rt_fire||(stb&&p_cpu_cyc)),\n   .wb_we(rt_fire||we),.wb_sel(rt_fire?4'hf:sel),.wb_adr(rt_fire?rt_addr:addr),.wb_dat_w(rt_fire?rt_data:wdata)")
replace(" neqxt_timer timer(",""" rtio_mmio rtio(.clk,.rst,.cyc(cyc&&rtio_selected),.stb(stb&&rtio_selected),
   .we,.addr,.wdata,.sel,.ack(rt_ack),.err(rt_err),.rdata(rt_rdata),
   .event_stb(rtio_event_stb),.event_addr(rt_addr),.event_data(rt_data),
   .event_reject(!rt_allowed||p_err),.spad_done,.ion_id,
   .now(rtio_now),.events(rtio_events),.last_event(rtio_last),.errors(rtio_errors));
 neqxt_timer timer(""")
Path("build/v210").mkdir(parents=True,exist_ok=True)
Path("build/v210/neqxt_soc_v210.sv").write_text(src)
