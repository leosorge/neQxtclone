import json
from pathlib import Path
from collections import Counter
m=json.loads(Path("mapped.json").read_text())["modules"]["neqxt_soc_v29"]
c=Counter(x["type"] for x in m["cells"].values())
lut=sum(c[f"LUT{i}"] for i in range(1,7))
ff=sum(n for k,n in c.items() if k.startswith(("FD","LD")))
bram=c["RAMB36E1"]+c["RAMB18E1"]/2
dsp=c["DSP48E1"]
rows=[("Logic LUT primitives",lut,63400),("FF/latch primitives",ff,126800),("BRAM36 equivalent",bram,135),("DSP48E1",dsp,240)]
lines=["V2.9 — actual Yosys xc7 mapped counts (no place/route)","Resource | Used | Capacity | Nominal remaining | Used %"]
for k,n,total in rows:
    lines.append(f"{k} | {n:g} | {total:g} | {total-n:g} | {100*n/total:.2f}%")
lines.append("LUT count excludes LUTRAM/SRL (see individual cell counts); BRAM equivalence ignores packing constraints.")
lines.extend(f"{k}: {n}" for k,n in sorted(c.items()))
out="\n".join(lines)+"\n"
Path("resources.txt").write_text(out)
Path("resources.json").write_text(json.dumps({"resources":[dict(resource=k,used=n,capacity=t,nominal_remaining=t-n) for k,n,t in rows],"cell_types":dict(c)},indent=2))
print(out)

assert bram >= 15, "64 KiB RAM was not inferred into sufficient block RAM"
