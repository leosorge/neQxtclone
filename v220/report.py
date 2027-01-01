from pathlib import Path
from collections import Counter
import json
m=json.loads(Path("mapped.json").read_text())["modules"]["neqxt_soc_v210"]
c=Counter(x["type"] for x in m["cells"].values())
lut=sum(c["LUT"+str(i)] for i in range(1,7))
ff=sum(n for k,n in c.items() if k.startswith(("FD","LD")))
bram=c["RAMB36E1"]+c["RAMB18E1"]/2
dsp=c["DSP48E1"]
rows=[("Logic LUT primitives",lut,63400),("FF/latch primitives",ff,126800),("BRAM36 equivalent",bram,135),("DSP48E1",dsp,240)]
lines=["V2.20: Yosys xc7 mapped counts, NOT Vivado or physical placement",
       "Resource | Used | Capacity | Nominal remaining | Used %"]
for k,n,t in rows:
    lines.append(f"{k} | {n:g} | {t:g} | {t-n:g} | {100*n/t:.2f}%")
lines.append("Logic LUT count excludes LUTRAM/SRL; mapped counts do not guarantee packing.")
lines.extend(f"{k}: {n}" for k,n in sorted(c.items()))
s="\n".join(lines)+"\n"
Path("resources.txt").write_text(s)
Path("resources.json").write_text(json.dumps({"tool":"Yosys","part":"xc7a100tfgg484-3","resources":[dict(resource=k,used=n,capacity=t,nominal_remaining=t-n) for k,n,t in rows],"cell_types":dict(c)},indent=2))
print(s)
assert 57 <= bram <=135, "256 KiB memory did not fit in expected block RAM range"
assert sum(c[k] for k in c if k.startswith("RAMB"))>0
assert all(n<=t for _,n,t in rows), "device capacity exceeded"
assert Path("mapped.edif").stat().st_size>10000
assert "(edif " in Path("mapped.edif").read_text()[:100]
