from pathlib import Path
import yaml
build=Path("build/v210").resolve()
edams=list(Path("build/ibex210").rglob("*.eda.yml"))
assert len(edams)==1,edams
edam=edams[0]
d=yaml.safe_load(edam.read_text())
files=[];includes=set()
for f in d["files"]:
    p=(edam.parent/f["name"]).resolve()
    if f.get("is_include_file"):
        includes.add(str((edam.parent/f["include_path"]).resolve()) if f.get("include_path") else str(p.parent))
    elif f.get("file_type") in ("systemVerilogSource","verilogSource"):
        files.append(str(p))
p=[Path(x) for x in files if Path(x).name=="ibex_top.sv"][0]
src=p.read_text()
old="logic unused_scramble_inputs ="
assert src.count(old)==1
p.write_text(src.replace(old,"wire unused_scramble_inputs ="))
assert any("rtio_sched.v" in x for x in files)
assert any("neqxt_soc_v210.sv" in x for x in files)
cmd="read_slang --top neqxt_soc_v210 -DSYNTHESIS "+" ".join([f"-I{x}" for x in sorted(includes)]+files)
(build/"synth.ys").write_text(cmd+"\nhierarchy -check -top neqxt_soc_v210\ncheck\nsynth_xilinx -family xc7 -top neqxt_soc_v210 -flatten -noiopad -noclkbuf\ncheck -assert\nstat\nwrite_json mapped.json\n")
