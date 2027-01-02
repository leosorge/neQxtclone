from pathlib import Path
import json,sys
root=Path(sys.argv[1])
reports=[json.loads(p.read_text()) for p in sorted(root.glob("*/observed.json"))]
expected={"all12","only11","bell","qasm","unsupported_pair","invalid_ion","repeated_readout"}
assert len(reports)==7 and {r["test"] for r in reports}==expected
assert all(r["protection"]["status"]=="PASS" and r["verified_against_fixture"] for r in reports)
assert len({r["input"]["base_sha256"] for r in reports})==len({r["protection"]["simulator_sha256"] for r in reports})==1
a=next(r for r in reports if r["test"]=="all12")
assert a["counts"]==list(range(1,13))
assert {p["ion_mask"] for p in a["ion_pulses"]}=={1<<q for q in range(12)}
assert {p["ion"] for p in a["readouts"][1:]}==set(range(12))
result={"status":"PASS","same_firmware":True,"same_simulator":True,"base_sha256":a["input"]["base_sha256"],"simulator_sha256":a["protection"]["simulator_sha256"],"verified_ions":list(range(12)),"mapping":[{"ion":q,"dds_pair":[2*(q%6),2*(q%6)+1],"board":1+(2*(q%6))//4,"logical_mask":1<<q,"synthetic_count":q+1} for q in range(12)],"cases":[dict(test=r["test"],probes=len(r["protection"]["boot_probes"]),**r["summary"]) for r in reports]}
(root/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
print("V233_RESULT",json.dumps(result,separators=(",",":")))
