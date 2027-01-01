from pathlib import Path
import yaml
build=Path("build/v29").resolve()
edams=list((build/"elab").rglob("*.eda.yml"))
assert len(edams)==1, edams
edam=edams[0]
d=yaml.safe_load(edam.read_text())
files=[]; includes=set(); defs={"SYNTHESIS":None}
for f in d["files"]:
    p=(edam.parent/f["name"]).resolve()
    if f.get("is_include_file"):
        includes.add(str((edam.parent/f["include_path"]).resolve()) if f.get("include_path") else str(p.parent))
    elif f.get("file_type") in ("systemVerilogSource","verilogSource") and p.name!="neqxt_soc.sv":
        files.append(str(p))
for key,p in d.get("parameters",{}).items():
    if p.get("paramtype")=="vlogdefine":
        defs[key]=p.get("default")
# Upstream declares an unused lint-only reduction as variable initialization.
# Slang correctly rejects runtime port references in initialization; use a wire
# declaration (continuous assignment) in the synthesis export only.
ibex_top=[Path(x) for x in files if Path(x).name=="ibex_top.sv"]
assert len(ibex_top)==1
p=ibex_top[0]
src=p.read_text()
old="logic unused_scramble_inputs ="
assert src.count(old)==1
p.write_text(src.replace(old,"wire unused_scramble_inputs ="))
files.append(str(build/"neqxt_soc_v29.sv"))
assert len(files)>20, files
flags=[f"-I{x}" for x in sorted(includes)]+[f"-D{k}"+(f"={v}" if v is not None else "") for k,v in defs.items()]
cmd="read_slang --top neqxt_soc_v29 "+" ".join(flags+files)
(build/"synth.ys").write_text(cmd+"\nhierarchy -check -top neqxt_soc_v29\ncheck\nsynth_xilinx -family xc7 -top neqxt_soc_v29 -flatten -noiopad -noclkbuf\ncheck -assert\nstat\nwrite_json mapped.json\n")
print("RTL files:",len(files),"Include dirs:",len(includes),"Defines:",defs)
