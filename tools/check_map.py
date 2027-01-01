"""Static check only: address coverage in RTL decoder vs exported CSV, not simulation."""
import csv,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=(root/'rtl/neqxt_peripherals.sv').read_text()
dec=src.split('always @* begin',1)[1].split('always @(posedge clk)',1)[0]
rows=list(csv.DictReader((root/'docs/registers.csv').open(encoding='utf-8-sig')))
fixed={int(x,16) for x in re.findall(r"^\s*32'h([0-9a-f]+):",dec,re.M)}
ranges=[(int(a,16),int(b,16)) for a,b in re.findall(r"a>=32'h([0-9a-f]+) && a<32'h([0-9a-f]+)",dec)]
assert ranges==[(0x2100,0x21c0),(0x2200,0x22c0),(0x3100,0x31c0)],ranges
assert all(re.search(rf'^\s*{n}: begin',dec,re.M) for n in (0,4,8))
expected=fixed|{a for lo,hi in ranges[:2] for a in range(lo,hi,4)}|{a+n for a in range(*ranges[2],16) for n in (0,4,8)}
actual={int(r['address'],16) for r in rows}
assert len(rows)==len(actual)==151
assert actual==expected,(actual-expected,expected-actual)
assert src.count('module neqxt_peripherals')==1
assert len(re.findall(r'\bmodule\b',re.sub(r'//[^\n]*','',src)))==1
print(f'PASS static address coverage: {len(actual)}/151, {len(fixed)} fixed + 96 DC + 36 DDS.')
