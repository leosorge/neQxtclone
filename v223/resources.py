import json
from pathlib import Path
from collections import Counter
p=Path("build/v223")
m=json.loads((p/"mapped.json").read_text())["modules"]["rtio223"]
c=Counter(x["type"] for x in m["cells"].values())
r={"scope":"RTIO scheduler plus logical drivers, not merged with SoC","logic_lut":sum(c[f"LUT{i}"] for i in range(1,7)),"ff_latch":sum(n for k,n in c.items() if k.startswith(("FD","LD"))),"bram36_equiv":c["RAMB36E1"]+c["RAMB18E1"]/2,"dsp48":c["DSP48E1"],"cells":dict(c)}
(p/"resources.json").write_text(json.dumps(r,indent=2))
print("V223_MAPPED",json.dumps(r))
assert r["logic_lut"]>0 and r["ff_latch"]>0
