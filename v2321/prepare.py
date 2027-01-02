from pathlib import Path
src=Path("build/v230/shared_timer/neqxt_soc_v225b.sv").read_text()
assert src.count(".PMPEnable(0)")==1
dst=Path("build/v2321/neqxt_soc_v225b.sv")
dst.parent.mkdir(parents=True,exist_ok=True)
dst.write_text(src.replace(".PMPEnable(0)",".PMPEnable(1),.PMPNumRegions(4),.PMPGranularity(0)"))
