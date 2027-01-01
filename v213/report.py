from pathlib import Path
import json
from collections import Counter
m=json.loads(Path("mapped.json").read_text())["modules"]["neqxt_soc_v210"]
c=Counter(x["type"] for x in m["cells"].values())
rows=[("Logic LUT",sum(c[f"LUT{i}"] for i in range(1,7)),63400),
("FF/latch",sum(n for k,n in c.items() if k.startswith(("FD","LD"))),126800),
("BRAM36 eq.",c["RAMB36E1"]+c["RAMB18E1"]/2,135),("DSP48E1",c["DSP48E1"],240)]
out="V2.13 full SoC resource mapping (no placement or routing)\n"
for k,n,t in rows: out+=f"{k}: {n:g} used / {t:g} total, {t-n:g} nominally free\n"
out+="Cell types: "+str(dict(c))+"\n"
print(out)
Path("resources.txt").write_text(out)
lut_equiv=rows[0][1]+4*c["RAM32M"]+4*c["RAM64M"]+c["RAM32X1S"]+c["RAM64X1S"]+2*c["RAM64X1D"]+2*c["RAM32X1D"]
out+=f"LUT including listed distributed RAM equivalents: {lut_equiv:g} / 63400, {63400-lut_equiv:g} nominally free\n"
print(out)
Path("resources.txt").write_text(out)
assert 64<=rows[2][1]<=135
