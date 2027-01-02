"""Controlled pair: only the Ibex PMP parameters change."""
import json
from pathlib import Path
b=Path("build/v2321_yosys")
off,on=[json.loads((b/v/"resources.json").read_text()) for v in ("pmp_off","pmp_on")]
p0,p1=[json.loads((b/v/"provenance.json").read_text()) for v in ("pmp_off","pmp_on")]
assert off["firmware_sha256"]==on["firmware_sha256"]
top0=(b/"pmp_off/neqxt_soc_v225b.sv").read_text()
top1=(b/"pmp_on/neqxt_soc_v225b.sv").read_text()
assert top0.replace(".PMPEnable(0)",".PMPEnable(1),.PMPNumRegions(4),.PMPGranularity(0)")==top1
def inputs(p):
    return [(Path(x["name"]).name,x["sha256"]) for x in p["rtl_files"] if Path(x["name"]).name!="neqxt_soc_v225b.sv"]
assert sorted(inputs(p0))==sorted(inputs(p1)), "Unexpected RTL difference"
rows=[]
for a,c in zip(off["resources"],on["resources"]):
    assert a["resource"]==c["resource"] and a["capacity"]==c["capacity"]
    rows.append(dict(resource=a["resource"],pmp_off=a["used"],pmp_on=c["used"],delta=c["used"]-a["used"],capacity=c["capacity"],remaining=c["nominal_remaining"],used_pct=100*c["used"]/c["capacity"]))
r=dict(part=on["part"],firmware_sha256=on["firmware_sha256"],same_other_rtl=True,resources=rows,lutram_off=off["lutram"],lutram_on=on["lutram"],srl_off=off["srl"],srl_on=on["srl"],limitations="Logic LUT primitives exclude LUTRAM/SRL; no placement, routing, timing or physical EEM/DDR/Ethernet/DRTIO.")
(b/"compare.json").write_text(json.dumps(r,indent=2)+"\n")
lines=["V2.32.1 | controlled PMP comparison","Resource | PMP off | PMP on | Delta | Capacity | Nominal remaining | Used %"]
for a in rows: lines.append("{resource} | {pmp_off:g} | {pmp_on:g} | {delta:+g} | {capacity:g} | {remaining:g} | {used_pct:.2f}".format(**a))
lines.extend([str(r["lutram_off"]),str(r["lutram_on"]),r["limitations"],r["firmware_sha256"]])
(b/"compare.txt").write_text("\n".join(lines)+"\n")
print("\n".join(lines))
print("V2321_COMPARE",json.dumps(r,separators=(",",":")))
