"""Package the static browser lab from the repository root."""
from pathlib import Path
import shutil
import sys
runtime=Path(sys.argv[1] if len(sys.argv)>1 else 'build/v231')
dest=Path(sys.argv[2] if len(sys.argv)>2 else 'build/lab')
dest.mkdir(parents=True,exist_ok=True)
for name in ('index.html','lab.css','lab.mjs','worker.mjs'):
    shutil.copyfile(Path('v231/web')/name,dest/name)
(dest/'runtime').mkdir(exist_ok=True)
for name in ('micropython.mjs','micropython.wasm','MICROPYTHON-LICENSE.txt','provenance.txt'):
    shutil.copyfile(runtime/name,dest/'runtime'/name)
(dest/'python').mkdir(exist_ok=True)
for name in ('v215/quantum.py','v219/qasm3.py','v228/compiler.py','v231/lab_backend.py'):
    shutil.copyfile(name,dest/'python'/Path(name).name)
print(dest)
