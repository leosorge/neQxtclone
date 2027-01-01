"""Generate Yosys synthesis input from the exact V2.19 FuseSoC export."""
from pathlib import Path
import yaml, json, hashlib, shutil
root = Path.cwd()
b = root / "build/v220"
edams = list((b/"elab").rglob("*.eda.yml"))
assert len(edams)==1, edams
edam=edams[0]
d=yaml.safe_load(edam.read_text())
files=[]; includes=set(); defs={"SYNTHESIS":None}
for f in d["files"]:
    p=(edam.parent/f["name"]).resolve()
    if f.get("is_include_file"):
        includes.add(str((edam.parent/f["include_path"]).resolve()) if f.get("include_path") else str(p.parent))
    elif f.get("file_type") in ("systemVerilogSource","verilogSource"):
        files.append(str(p))
for key,p in d.get("parameters",{}).items():
    if p.get("paramtype")=="vlogdefine":
        defs[key]=p.get("default")
tops=[Path(x) for x in files if Path(x).name=="neqxt_soc_v210.sv"]
assert len(tops)==1 and tops[0].read_bytes()==(root/"build/v214/neqxt_soc_v210.sv").read_bytes()
top=tops[0].read_text()
assert 'ram[0:65535]' in top and '$readmemh("firmware.hex",ram)' in top
assert len(files)>20,files
# Same lint-only continuous assignment adjustment as V2.9. Only exported copy.
ib=[Path(x) for x in files if Path(x).name=="ibex_top.sv"]
assert len(ib)==1
p=ib[0]; src=p.read_text(); old="logic unused_scramble_inputs ="
assert src.count(old)==1
p.write_text(src.replace(old,"wire unused_scramble_inputs ="))
shutil.copyfile(root/"build/firmware219/firmware.hex",b/"firmware.hex")
fw=(b/"firmware.hex").read_text().splitlines()
assert len(fw)==65536 and any(int(x,16) for x in fw)
flags=[f"-I{x}" for x in sorted(includes)]+[f"-D{k}"+(f"={v}" if v is not None else "") for k,v in defs.items()]
# CI paths are space-free; reject unexpected paths rather than emit broken commands.
assert all(not any(c in x for c in ' \t\n"') for x in flags+files)
(b/"synth.ys").write_text("read_slang --top neqxt_soc_v210 "+" ".join(flags+files)+"\n"
    "hierarchy -check -top neqxt_soc_v210\n"
    "check\nsynth_xilinx -family xc7 -top neqxt_soc_v210 -flatten -noiopad -noclkbuf\n"
    "delete t:$scopeinfo\ncheck -assert\nstat\nwrite_json mapped.json\nwrite_edif mapped.edif\n")
(b/"provenance.json").write_text(json.dumps({
    "top":"neqxt_soc_v210","part":"xc7a100tfgg484-3","clock_target_mhz":125,
    "flow":"Yosys synthesis; Vivado not inferred from these reports",
    "firmware_sha256":hashlib.sha256((b/"firmware.hex").read_bytes()).hexdigest(),
    "rtl_files":[{"name":str(Path(x).relative_to(b)) if Path(x).is_relative_to(b) else Path(x).name,"sha256":hashlib.sha256(Path(x).read_bytes()).hexdigest()} for x in files],
    "ibex_export_adjustment":"unused_scramble_inputs lint-only declaration: wire",
    "excluded":"pinout, physical EEM, clock/reset, DDR3, Ethernet, DRTIO; no bitstream"
},indent=2))
print("V2.20 export",len(files),"RTL inputs;",len(fw),"32-bit firmware words")
