"""Export each FuseSoC design to the same full XC7 synthesis flow."""
from pathlib import Path
import yaml,json,hashlib,shutil,sys
variant=sys.argv[1]
assert variant in ("pmp_off","pmp_on")
root=Path.cwd()
b=root/"build/v2321_yosys"/variant
edams=list((b/"elab").rglob("*.eda.yml"))
assert len(edams)==1,edams
edam=edams[0];d=yaml.safe_load(edam.read_text())
files=[];includes=set();defs={"SYNTHESIS":None}
for f in d["files"]:
    p=(edam.parent/f["name"]).resolve()
    if f.get("is_include_file"):
        includes.add(str((edam.parent/f["include_path"]).resolve()) if f.get("include_path") else str(p.parent))
    elif f.get("file_type") in ("systemVerilogSource","verilogSource"):
        files.append(str(p))
for key,p in d.get("parameters",{}).items():
    if p.get("paramtype")=="vlogdefine":
        defs[key]=p.get("default")
tops=[Path(x) for x in files if Path(x).name=="neqxt_soc_v225b.sv"]
assert len(tops)==1 and tops[0].read_bytes()==(b/"neqxt_soc_v225b.sv").read_bytes()
top=tops[0].read_text()
assert 'ram[0:65535]' in top and '$readmemh("firmware.hex",ram)' in top
assert "RegFileFPGA" in top
assert "neqxt_timer_shared" in top
assert (".PMPEnable(1),.PMPNumRegions(4),.PMPGranularity(0)" in top)==(variant=="pmp_on")
assert len(files)>20
# Same lint-only export-copy adjustment as V2.20, not upstream repository.
ib=[Path(x) for x in files if Path(x).name=="ibex_top.sv"]
assert len(ib)==1
p=ib[0];s=p.read_text();old="logic unused_scramble_inputs ="
assert s.count(old)==1
p.write_text(s.replace(old,"wire unused_scramble_inputs ="))
shutil.copyfile(root/"build/firmware232/firmware.hex",b/"firmware.hex")
fw=(b/"firmware.hex").read_text().splitlines()
assert len(fw)==65536 and any(int(x,16) for x in fw)
flags=[f"-I{x}" for x in sorted(includes)]+[f"-D{k}"+(f"={v}" if v is not None else "") for k,v in defs.items()]
assert all(not any(c in x for c in ' \t\n"') for x in flags+files)
(b/"synth.ys").write_text("read_slang --top neqxt_soc_v225b "+" ".join(flags+files)+"\n"
    "hierarchy -check -top neqxt_soc_v225b\ncheck\n"
    "synth_xilinx -family xc7 -top neqxt_soc_v225b -flatten -noiopad -noclkbuf\n"
    "delete t:$scopeinfo\ncheck -assert\nstat\nwrite_json mapped.json\nwrite_edif mapped.edif\n")
(b/"provenance.json").write_text(json.dumps({
 "variant":variant,"top":"neqxt_soc_v225b","part":"xc7a100tfgg484-3",
 "clock_target_mhz":125,"flow":"Yosys xc7 synthesis, no place/route",
 "firmware_sha256":hashlib.sha256((b/"firmware.hex").read_bytes()).hexdigest(),
 "rtl_files":[{"name":str(Path(x).relative_to(b)) if Path(x).is_relative_to(b) else Path(x).name,"sha256":hashlib.sha256(Path(x).read_bytes()).hexdigest()} for x in files],
 "ibex_export_adjustment":"unused_scramble_inputs lint-only declaration: wire",
 "excluded":"pinout, physical EEM, clock/reset implementation, DDR3, Ethernet, DRTIO; no bitstream"
},indent=2))
print("V2321 Yosys export",variant,len(files),"RTL inputs;",len(fw),"32-bit RAM words")
