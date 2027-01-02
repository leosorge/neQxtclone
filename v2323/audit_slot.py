"""Verify the injected source belongs to the R-- PT_LOAD segment, not RX/RW."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v232.load_program import MARK,SIZE
b=Path(sys.argv[1]);binary=(b/"firmware.bin").read_bytes()
elf=(b/"firmware.elf").read_bytes()
audit=json.loads((b/"elf_permissions.json").read_text())
assert audit["status"]=="PASS" and binary.count(MARK)==1
off=binary.index(MARK)
origin=audit["segments"][0]["start"]
start=origin+off;end=start+12+SIZE
matches=[s for s in audit["segments"] if s["start"]<=start and end<=s["start"]+s["file_bytes"]]
assert len(matches)==1 and matches[0]["permissions"]=="R--",matches
s=matches[0];fileoff=s["offset"]+start-s["start"]
assert elf[fileoff:fileoff+12+SIZE]==binary[off:off+12+SIZE]==MARK+bytes(4+SIZE)
r=dict(status="PASS",start=start,end=end,slot_offset=off,source_max_bytes=SIZE,permissions=s["permissions"],base_sha256=hashlib.sha256(binary).hexdigest(),elf_sha256=hashlib.sha256(elf).hexdigest())
(b/"slot.json").write_text(json.dumps(r,indent=2)+"\n")
print("PASS source slot",hex(start),hex(end),s["permissions"])
