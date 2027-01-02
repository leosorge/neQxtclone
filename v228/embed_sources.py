from pathlib import Path
import json
out=Path("build/firmware228/sequence_sources.h")
out.parent.mkdir(parents=True,exist_ok=True)
parts=[("quantum_src","v215/quantum.py"),("qasm_src","v219/qasm3.py"),("compiler_src","v228/compiler.py"),("bell_src","v228/bell.qasm"),("target_src","v228/test_target.py")]
with out.open("w") as a:
    for name,p in parts:
        a.write("static const char "+name+"[]=\n")
        for line in Path(p).read_text().splitlines(keepends=True):
            a.write(json.dumps(line)+"\n")
        a.write(";\n")
