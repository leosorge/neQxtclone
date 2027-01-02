"""Generate controlled full SoC variants from the exact V2.28 top."""
from pathlib import Path
import runpy
runpy.run_path("v225b/prepare.py")
base=Path("build/v225b/neqxt_soc_v225b.sv").read_text()
assert base.count("RegFileFF")==1 and base.count("neqxt_timer timer(")==1
for variant in ("baseline","fpga_regfile","shared_timer"):
    s=base
    if variant!="baseline":
        s=s.replace("RegFileFF","RegFileFPGA")
    if variant=="shared_timer":
        s=s.replace("neqxt_timer timer(.clk,.rst,","neqxt_timer_shared timer(.clk,.rst,.rtio_time(rtio_now),")
    p=Path("build/v230")/variant/"neqxt_soc_v225b.sv"
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s)
