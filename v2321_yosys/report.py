from pathlib import Path
from collections import Counter
import json
m=json.loads(Path("mapped.json").read_text())["modules"]["neqxt_soc_v225b"]
c=Counter(x["type"] for x in m["cells"].values())
prov=json.loads(Path("provenance.json").read_text())
lut=sum(c["LUT"+str(i)] for i in range(1,7))
ff=sum(n for k,n in c.items() if k.startswith(("FD","LD")))
bram=c["RAMB36E1"]+c["RAMB18E1"]/2
dsp=c["DSP48E1"]
lutram={k:n for k,n in sorted(c.items()) if k.startswith("RAM") and not k.startswith("RAMB")}
srl={k:n for k,n in sorted(c.items()) if k.startswith("SRL")}
rows=[("Logic LUT primitives",lut,63400),("FF/latch primitives",ff,126800),("BRAM36 equivalent",bram,135),("DSP48E1",dsp,240)]
lines=["V2.32.1 "+prov["variant"]+": Yosys xc7, NOT Vivado or physical placement",
       "Resource | Used | Capacity | Nominal remaining | Used %"]
for k,n,t in rows:lines.append(f"{k} | {n:g} | {t:g} | {t-n:g} | {100*n/t:.2f}%")
lines+=["Logic LUT count excludes distributed RAM/SRL and packing.",
        "LUTRAM cells: "+str(lutram),"SRL cells: "+str(srl),
        "Firmware SHA256: "+prov["firmware_sha256"]]
lines.extend(f"{k}: {n}" for k,n in sorted(c.items()))
s="\n".join(lines)+"\n"
Path("resources.txt").write_text(s)
r={"variant":prov["variant"],"tool":"Yosys","part":prov["part"],"firmware_sha256":prov["firmware_sha256"],
 "resources":[dict(resource=k,used=n,capacity=t,nominal_remaining=t-n) for k,n,t in rows],
 "lutram":lutram,"srl":srl,"cell_types":dict(c)}
Path("resources.json").write_text(json.dumps(r,indent=2))
print(s)
print("V2321_YOSYS_RESULT",json.dumps(r,separators=(",",":")))
assert 57<=bram<=135
assert all(n<=t for _,n,t in rows)
assert Path("mapped.edif").stat().st_size>10000 and "(edif " in Path("mapped.edif").read_text()[:100]
