"""Verify all cases used identical executable/base firmware and record their results."""
from pathlib import Path
import json,sys
root=Path(sys.argv[1]);paths=sorted(root.glob("*/observed.json"))
reports=[json.loads(p.read_text()) for p in paths]
assert reports and all(r["protection"]["status"]=="PASS" for r in reports)
expected={"bell","xx","rotations","qasm","unmapped","syntax_error","loop","custom_valid"}
if sys.argv[2]=="custom":expected={"custom"}
assert {r["test"] for r in reports}==expected and len(reports)==len(expected)
assert len({r["input"]["base_sha256"] for r in reports})==1
assert len({r["protection"]["simulator_sha256"] for r in reports})==1
assert len({r["input"]["source_sha256"] for r in reports})==len(reports)
out=dict(status="PASS",same_firmware=True,same_simulator=True,base_sha256=reports[0]["input"]["base_sha256"],simulator_sha256=reports[0]["protection"]["simulator_sha256"],cases=[dict(test=r["test"],probes=len(r["protection"]["boot_probes"]),verified_against_fixture=r["verified_against_fixture"],**r["summary"]) for r in reports])
(root/"summary.json").write_text(json.dumps(out,indent=2)+"\n")
print("V2323_RESULT",json.dumps(out,separators=(",",":")))
