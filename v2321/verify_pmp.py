"""Read the actual boot-probe mailbox transitions observed by Verilator."""
import sys,json
from pathlib import Path
folder=Path(sys.argv[1])
r=json.loads((folder/'observed.json').read_text())
m=r['mail']
expected=['0x23210001','0x23210002','0x23210011','0x23210012','0x23210013','0x23210014','0x2321600d']
actual=[a for a in m if a['code'].startswith('0x2321')]
assert [a['code'] for a in actual]==expected,actual
assert all(a['events']==0 for a in actual),actual
assert r['summary']['status']=='PASS'
tests=['CSR permissions and lock readback','read code/constants, read/write data','write to RX trapped mcause=7','write to R trapped mcause=7','fetch from RW trapped mcause=1','fetch from R trapped mcause=1','trap vector restored; boot resumed']
result={'status':'PASS','probes':[dict(test=t,**a) for t,a in zip(tests,actual)],'bell':r['summary'],'input':r['input']}
(folder/'pmp_report.json').write_text(json.dumps(result,indent=2))
for t,a in zip(tests,actual):print('PASS PMP',t,a['code'],a['cycle'])
