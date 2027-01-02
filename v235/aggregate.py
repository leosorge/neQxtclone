import json,sys,itertools
from pathlib import Path
root=Path(sys.argv[1])
reports={r["test"]:r for p in root.glob("*/observed.json") for r in [json.loads(p.read_text())]}
expected={"batch"+str(i) for i in range(6)}|{"cross_zz","cross_xy","cross_yx","bad_pairs","all12","bell","qasm","repeated_readout"}
assert set(reports)==expected
assert all(r["verified_against_fixture"] and r["protection"]["status"]=="PASS" for r in reports.values())
assert len({r["input"]["base_sha256"] for r in reports.values()})==len({r["protection"]["simulator_sha256"] for r in reports.values()})==1
pairs=[tuple(p) for n,r in reports.items() if n.startswith("batch") for p in r["xx_pairs"]]
valid={p for p in itertools.combinations(range(12),2) if p[0]%6!=p[1]%6}
assert len(pairs)==60 and set(pairs)==valid
assert reports["bad_pairs"]["summary"]["status"]=="REJECT" and reports["repeated_readout"]["summary"]["status"]=="REJECT"
assert reports["all12"]["counts"]==list(range(1,13))
e=lambda name:reports[name]["model"]["parity"]
f=(1-e("cross_xy")-e("cross_yx")+e("cross_zz"))/4
assert abs(f-1)<1e-10
result={"schema":"neqxt.v235.result.v1","status":"PASS","verified_pairs":sorted(valid),"blocked_pairs":[[i,i+6] for i in range(6)],"matrix_total":66,"cross_model":{"pair":[5,10],"ideal_ms_fidelity":f,"scope":"model only"},"cases":[{"test":n,"xx_pairs":r["xx_pairs"],**r["summary"],"pmp_probes":len(r["protection"]["boot_probes"])} for n,r in sorted(reports.items())],"base_sha256":reports["all12"]["input"]["base_sha256"],"simulator_sha256":reports["all12"]["protection"]["simulator_sha256"]}
(root/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
print("PASS V235",len(reports),"fixtures",len(pairs),"unique pairs, 6 blocked; cross-pair MODEL fidelity",f)
