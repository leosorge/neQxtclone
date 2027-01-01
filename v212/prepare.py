from pathlib import Path
import runpy
runpy.run_path("v210/prepare.py")
s=Path("build/v210/neqxt_soc_v210.sv").read_text()
for a,b in [
 ("ram[0:16383]", "ram[0:65535]"),
 ("addr[31:16]==RAM_BASE[31:16]", "addr[31:18]==RAM_BASE[31:18]"),
 ("i_addr[31:16]!=RAM_BASE[31:16]", "i_addr[31:18]!=RAM_BASE[31:18]"),
 ("ram[i_addr[15:2]]", "ram[i_addr[17:2]]"),
 ("ram[addr[15:2]]", "ram[addr[17:2]]"),
]:
 assert a in s,a
 s=s.replace(a,b)
Path("build/v212").mkdir(parents=True,exist_ok=True)
Path("build/v212/neqxt_soc_v210.sv").write_text(s)
