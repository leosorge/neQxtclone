"""Generate single-scheduler Ibex SoC; remove all legacy actuator paths."""
from pathlib import Path
import runpy
runpy.run_path("v214/prepare.py")
s=Path("build/v214/neqxt_soc_v210.sv").read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub("module neqxt_soc_v210(", "module neqxt_soc_v225b(")
a=s.index(" input logic clk,rst,")
b=s.index(" output wire cpu_fault,",a)
s=s[:a]+""" input logic clk,rst,interlock_ok,irq_external,uart_rx,
 input wire dc_configured,dds_configured,sampler_configured,oven_configured,
 input wire [3:0] urukul_rev9,dds_miso,ttl_in,
 input wire adc_miso,
 output wire uart_tx,uart_frame_error,uart_overflow,irq_timer,irq_software,
 output wire [63:0] rtio_now,
 output wire [31:0] rtio_events,spad_count,
 output wire [7:0] rtio_errors,
 output wire dc_cs_n,dc_sclk,dc_ldac_n,
 output wire [2:0] dc_sdi,sync_candidate,faults,
 output wire [3:0] dds_sclk,dds_mosi,dds_update,ttl_out,
 output wire [11:0] dds_cs,laser_candidate,laser_gate,
 output wire adc_cnv,adc_sclk,adc_cs_n,oven_candidate,rf_gate,spad_result,
 output wire [127:0] samples,
 output wire permit,
 output logic [31:0] sim_mailbox,transactions,errors,
"""+s[b:]
sub(" logic p_ack,p_err,ram_ack;", " logic ram_ack;")
sub(" logic [31:0] p_rdata,ram_rdata;", " logic [31:0] ram_rdata;")
sub(" wire peripheral_selected=addr<32'h00006000;","")
a=s.index(" wire rtio_selected=")
b=s.index(" wire [31:0] t_rdata;",a)
s=s[:a]+""" wire rtio_selected=(addr>=32'h8000 && addr<32'h8100)||(addr>=32'h9100&&addr<32'h9400);
 wire rt_ack,rt_err;
 wire [31:0] rt_rdata;
 // Simulation-only latched permit. Requires reset after loss of interlock.
 (* ASYNC_REG="TRUE" *) logic [1:0] il_sync;
 logic qualified,locked;
 always_ff @(posedge clk) begin
   if(rst)begin il_sync<=0;qualified<=0;locked<=0;end
   else begin
     il_sync<={il_sync[0],interlock_ok};
     if(&il_sync)qualified<=1;
     if(qualified&&!(&il_sync))locked<=1;
   end
 end
 assign permit=qualified&&!locked&&(&il_sync)&&!cpu_fault;
"""+s[b:]
sub(" assign dc0=dc_codes[15:0];","")
sub("     if(peripheral_selected) begin ack=p_ack&&!rtio_event_stb;err=p_err&&!rtio_event_stb;rdata=p_rdata;end\n     else if(ram_selected)","     if(ram_selected)")
a=s.index(" neqxt_peripherals peripherals(")
b=s.index(" neqxt_uart uart(",a)
s=s[:a]+""" rtio225 rtio(.clk,.rst,.cyc(cyc&&rtio_selected),.stb(stb&&rtio_selected),
   .we,.addr,.wdata,.sel,.ack(rt_ack),.err(rt_err),.rdata(rt_rdata),
   .permit,.dc_configured,.dds_configured,.sampler_configured,.oven_configured,
   .urukul_rev9,.dds_miso,.init_ready(),.att_shadow(),.urukul_status(),
   .maintenance_busy(),.maintenance_fault(),.sync_candidate,.ttl_in,.adc_miso,
   .now(rtio_now),.events(rtio_events),.errors(rtio_errors),
   .dc_cs_n,.dc_sclk,.dc_ldac_n,.dc_sdi,.dds_sclk,.dds_mosi,.dds_update,.dds_cs,
   .adc_cnv,.adc_sclk,.adc_cs_n,.samples,.ttl_out,.oven_candidate,.laser_candidate,
   .laser_gate,.rf_gate,.pending(),.committed(),.faults,.spad_count,.spad_result);
"""+s[b:]
p=Path("build/v225b/neqxt_soc_v225b.sv")
p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(s)
