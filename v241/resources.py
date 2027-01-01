import json
from pathlib import Path
from collections import Counter
p=Path("build/v241")
results={}
for variant,top in [('baseline','rtio224'),('distributed','rtio241'),('block','rtio241')]:
 m=json.loads((p/f"{variant}.json").read_text())["modules"][top]
 c=Counter(x["type"] for x in m["cells"].values())
 r={"logic_lut":sum(c[f"LUT{i}"] for i in range(1,7)),"ff_latch":sum(n for k,n in c.items() if k.startswith(("FD","LD"))),"bram36_equiv":c["RAMB36E1"]+c["RAMB18E1"]/2,"dsp48":c["DSP48E1"],"ram32m":c["RAM32M"],"cells":dict(c)}
 results[variant]=r
 print("V241_MAPPED",variant,json.dumps(r))
assert results["distributed"]["ff_latch"]<results["baseline"]["ff_latch"]
assert results["block"]["ff_latch"]<results["baseline"]["ff_latch"]
assert results["block"]["bram36_equiv"]>results["distributed"]["bram36_equiv"]
(p/"resources.json").write_text(json.dumps(results,indent=2))
