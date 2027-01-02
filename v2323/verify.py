"""Verify PMP boot on every fixture, and source injection without executable changes."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v232.verify import expected_trace
from v232.load_program import load_image
folder,bundle=map(Path,sys.argv[1:3]);fixture=sys.argv[3]
r=json.loads((folder/"observed.json").read_text())
slot=json.loads((bundle/"slot.json").read_text())
base=(bundle/"firmware.bin").read_bytes();source=(folder/"program.py").read_bytes()
image,off=load_image(base,source)
observed=b"".join(int(x,16).to_bytes(4,"little") for x in (folder/"firmware.hex").read_text().splitlines())
assert image==observed and off==slot["slot_offset"]
assert r["input"]["base_sha256"]==slot["base_sha256"]==hashlib.sha256(base).hexdigest()
assert r["input"]["image_sha256"]==hashlib.sha256(image).hexdigest()
assert r["input"]["source_sha256"]==hashlib.sha256(source).hexdigest()
expected=["0x23210001","0x23210002","0x23210011","0x23210012","0x23210013","0x23210014","0x2321600d"]
actual=[a for a in r["mail"] if a["code"].startswith("0x2321")]
assert [a["code"] for a in actual]==expected and all(a["events"]==0 for a in actual)
assert all(a["cycle"]<b["cycle"] for a,b in zip(actual,actual[1:]))
guest=[a for a in r["mail"] if a["code"]=="0x23200100"]
assert len(guest)==1 and guest[0]["cycle"]>actual[-1]["cycle"]
s=r["summary"]
assert s["status"] in ("PASS","REJECT","TIMEOUT") and s["uart_error"]==0
if s["status"]!="TIMEOUT":assert s["interlock_latched"]==1
if fixture=="custom_valid":
    # Independent reference, no execution of the custom source on CPython.
    # q0 RX pi/4, q1 RX -pi/2, RZ q0 pi/2 then RY q0 pi/2,
    # terminal readout in reverse order.
    plan=[(1,0,80,0,0),(1,1,168,32896,0),(1,0,160,0,0),(3,1,128,0,0),(3,0,128,0,0)]
    profiles,pulses,events,counts=expected_trace(plan)
    assert [(x["board"],x["channel"],x["ftw"],x["phase"],x["asf"]) for x in r["profiles"]]==profiles
    assert [(x["mask"],x["duration_ticks"]) for x in r["pulses"]]==pulses
    assert s["status"]=="PASS" and s["events"]==events and s["verified"]==16 and r["counts"]==counts
    assert "CUSTOM_PROTECTED_USER" in r["uart"]
    r["verified_against_fixture"]=True
r["test"]=fixture
r["protection"]={"version":"V2.32.3","status":"PASS","boot_probes":actual,"source_slot":slot,
                 "simulator_sha256":hashlib.sha256((bundle/"simulator").read_bytes()).hexdigest(),
                 "scope":"PMP W^X, not privilege isolation or a secure sandbox"}
(folder/"observed.json").write_text(json.dumps(r,indent=2)+"\n")
(folder/"pmp_report.json").write_text(json.dumps(r["protection"],indent=2)+"\n")
print("PASS protected",fixture,"guest",s["status"],"boot probes",len(actual),"slot R--",s["cycles"],"cycles")
