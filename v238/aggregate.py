"""Verify actual speedup without changing the ideal quantum distribution."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import v237.noise as noise
root=Path(sys.argv[1]);mode=sys.argv[2]
r={d["test"]:d for p in root.glob("*/observed.json") for d in [json.loads(p.read_text())]}
expected={f"ghz{n}_{b}" for n in (3,6,12) for b in ("z","x")}|{"ghz12_yyx","ghz12_minus_x","overflow","all12","bell","bad_pairs","qasm","repeated_readout","custom_valid"}
assert set(r)==({"custom"} if mode=="custom" else expected)
assert all(d["protection"]["status"]=="PASS" for d in r.values())
base={d["input"]["base_sha256"] for d in r.values()};sim={d["protection"]["simulator_sha256"] for d in r.values()}
assert len(base)==len(sim)==1
result=dict(schema="neqxt.v238.result.v1",status="PASS",mode=mode,base_sha256=next(iter(base)),simulator_sha256=next(iter(sim)),cases=[])
for name,d in sorted(r.items()):
    x=dict(test=name,**d["summary"],pmp_probes=len(d["protection"]["boot_probes"]),timing=d.get("timing"))
    if mode!="custom":
        assert d["verified_against_fixture"]
        if name.startswith("ghz"):
            old=json.loads((Path("v236/evidence")/name/"observed.json").read_text())
            assert old["input"]["source_sha256"]==d["input"]["source_sha256"]
            assert old["profiles"]==d["profiles"]
            assert [(p["mask"],p["duration_ticks"]) for p in old["pulses"]]==[(p["mask"],p["duration_ticks"]) for p in d["pulses"]]
            assert old["counts"]==d["counts"]
            assert d["model"]["max_probability_error"]<1e-10
            oldspan=old["pulses"][-1]["start_tick"]+old["pulses"][-1]["duration_ticks"]-old["pulses"][0]["start_tick"]
            assert d["timing"]["span_ticks"]<oldspan
            x["baseline_span_ticks"]=oldspan;x["speedup"]=oldspan/d["timing"]["span_ticks"]
            x["baseline_events"]=old["summary"]["events"]
        if name in ("overflow","bad_pairs","repeated_readout"):assert d["summary"]["status"]=="REJECT"
    result["cases"].append(x)
if mode!="custom":
    # Recompute the same reference noise model using NEW observed timing only.
    oldcfg=json.loads(Path("v237/evidence/summary.json").read_text())["results"]
    noise.BASE=result["base_sha256"];noise.SIM=result["simulator_sha256"]
    result["noise_reference"]=[]
    for n in (3,6,12):
        # Aggregate artifact paths have prefix, arrange links for model reader.
        droot=root/"model-traces";droot.mkdir(exist_ok=True)
        for basis in ("z","x"):
            name=f"ghz{n}_{basis}";dest=droot/name;dest.mkdir(exist_ok=True)
            (dest/"observed.json").write_text(json.dumps(r[name]))
        _,gz=noise.load_trace(droot,f"ghz{n}_z");_,gx=noise.load_trace(droot,f"ghz{n}_x")
        m=noise.combine(n,gz,gx,noise.SCENARIOS["reference"],"observed")
        prev=oldcfg[str(n)]["reference"]["observed"]
        assert m["prep_schedule_ms"]<prev["prep_schedule_ms"] and m["prep_fidelity"]>prev["prep_fidelity"]
        result["noise_reference"].append(dict(n=n,before=prev,after=m))
(root/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
print("PASS V238",len(r),"cases")
if mode!="custom":
 print([(x["test"],x.get("speedup")) for x in result["cases"] if x.get("speedup")])
 print(result["noise_reference"])
