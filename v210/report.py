from pathlib import Path
import json
from collections import Counter
m=json.loads(Path("mapped.json").read_text())["modules"]["neqxt_soc_v210"]
c=Counter(x["type"] for x in m["cells"].values())
rows=[("Logic LUT",sum(c[f"LUT{i}"] for i in range(1,7)),63400),
("FF/latch",sum(n for k,n in c.items() if k.startswith(("FD","LD"))),126800),
("BRAM36 eq.",c["RAMB36E1"]+c["RAMB18E1"]/2,135),("DSP48E1",c["DSP48E1"],240)]
out="V2.10 full SoC resource mapping (no placement or routing)\n"
for k,n,t in rows: out+=f"{k}: {n:g} used / {t:g} total, {t-n:g} nominally free\n"
out+="Cell types: "+str(dict(c))+"\n"
print(out)
Path("resources.txt").write_text(out)
assert rows[2][1]>=16
