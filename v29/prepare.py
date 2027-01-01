"""Generate synthesis view from exact V2.8 RTL, surfacing digital control outputs."""
from pathlib import Path
src = Path("v28/rtl/neqxt_soc.sv").read_text()
def replace(old, new):
    global src
    assert src.count(old) == 1, old
    src = src.replace(old,new)
replace("module neqxt_soc(", "module neqxt_soc_v29(")
replace(" input logic clk,rst,interlock_ok,spad_pulse,", """ input logic clk,rst,interlock_ok,spad_pulse,
 input logic [31:0] rf_monitor,
 output wire [31:0] rf_freq_hz,
 output wire [15:0] oven_setpoint,
 output wire [767:0] dc_codes,
 output wire dc_commit,
 output wire [383:0] dds_freq_hz,
 output wire [191:0] dds_phase,dds_amp,
 output wire [3:0] ion_id,
 output wire spad_done,""")
replace(" wire [767:0] dc_codes;","")
replace(".rf_monitor(32'h12345678)", ".rf_monitor(rf_monitor)")
replace(".rf_freq_hz(),\n   .oven_setpoint(),.dc_codes,.dc_commit(),.dds_freq_hz(),.dds_phase(),.dds_amp(),\n   .ion_id(),.spad_done()", ".rf_freq_hz,.oven_setpoint,.dc_codes,.dc_commit,.dds_freq_hz,.dds_phase,.dds_amp,.ion_id,.spad_done")
# Make both synchronous memory read ports explicit, without reset or output
# mux inside the inferred memory port. Valid/err still govern when the CPU
# consumes the data; when invalid the data is intentionally don't-care.
replace(" logic [31:0] ram[0:16383];", ' (* ram_style="block" *) logic [31:0] ram[0:16383];')
replace(" assign i_gnt=i_req&&!rst;", """ assign i_gnt=i_req&&!rst;
 always_ff @(posedge clk) begin
   i_data <= ram[i_addr[15:2]];
   ram_rdata <= ram[addr[15:2]];
 end""")
replace("if(rst) begin i_valid<=0; i_data<=0; i_err<=0; end", "if(rst) begin i_valid<=0; i_err<=0; end")
replace("       i_data<=i_addr[31:16]==RAM_BASE[31:16] ? ram[i_addr[15:2]] : 32'b0;", "")
replace("ram_ack<=0; ram_rdata<=0; sim_mailbox<=0;", "ram_ack<=0; sim_mailbox<=0;")
replace("ram_ack<=1; ram_rdata<=ram[addr[15:2]];", "ram_ack<=1;")
# The original simulation-only counters/mailbox/debug are intentionally retained;
# slightly conservative resource estimates, no physical pad allocation.
out = Path("build/v29/neqxt_soc_v29.sv")
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(src)
