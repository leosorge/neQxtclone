from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v236.model import verify_distribution,reconstruct
root=Path(sys.argv[1])
r={d["test"]:d for p in root.glob("*/observed.json") for d in [json.loads(p.read_text())]}
expected={f"ghz{n}_{basis}" for n in (3,6,12) for basis in ("z","x")}|{"ghz12_yyx","ghz12_minus_x","overflow"}
assert set(r)==expected
base="3d3c8b41c9a27fc78d3f8d13beee3b16330ca1dccb9acfe4b3a5305bba01d4cb"
sim="54021b4b527ccb6dbe9686f2b288e02ad52b238589497f20b0a6706904ab9b33"
assert all(d["verified_against_fixture"] and d["protection"]["status"]=="PASS" and d["input"]["base_sha256"]==base and d["protection"]["simulator_sha256"]==sim for d in r.values())
assert r["overflow"]["summary"]["status"]=="REJECT" and not r["overflow"]["pulses"]
cases=[]
for name,d in sorted(r.items()):
    x=dict(test=name,**d["summary"],xx_pairs=d["xx_pairs"],pmp_probes=len(d["protection"]["boot_probes"]))
    if name!="overflow":
        n=d["model"]["n"];m=verify_distribution(name,reconstruct(d,n));assert m==d["model"]
        assert len(d["xx_pairs"])==n-1
        assert {tuple(p) for p in d["xx_pairs"]}==({(0,i) for i in range(1,n) if i!=6}|({(1,6)} if n==12 else set()))
        x["model"]={k:v for k,v in m.items() if k!="probabilities"}
    cases.append(x)
sizes=[]
for n in (3,6,12):
    p=r[f"ghz{n}_z"]["model"]["endpoint_population"]
    x=r[f"ghz{n}_x"]["model"]["parity"]
    # F >= P+(<X^n>-1)/2; biseparable states F<=1/2.
    f=p+(x-1)/2
    assert abs(f-1)<1e-10
    sizes.append(dict(n=n,p_endpoints=p,x_parity=x,fidelity_lower_bound=f,genuine_entanglement_threshold=.5,xx_gates=n-1,plan_steps_z=len(r[f"ghz{n}_z"]["pulses"]),plan_steps_x=len(r[f"ghz{n}_x"]["pulses"])))
for name in ("ghz12_yyx","ghz12_minus_x"):assert abs(r[name]["model"]["parity"]+1)<1e-10
out=dict(schema="neqxt.v236.result.v1",status="PASS",scope="ideal model, not measured ions",base_sha256=base,simulator_sha256=sim,plan_capacity=64,ghz=sizes,classical_mixture=dict(endpoint_population=1,x_parity=0,fidelity_lower_bound=.5),cases=cases)
(root/"summary.json").write_text(json.dumps(out,indent=2)+"\n")
print("PASS",len(cases),"GHZ-3/6/12, 12-ion coherence checks; V2.35 binary identical")
