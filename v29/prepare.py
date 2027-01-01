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
# The original simulation-only counters/mailbox/debug are intentionally retained;
# slightly conservative resource estimates, no physical pad allocation.
out = Path("build/v29/neqxt_soc_v29.sv")
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(src)
