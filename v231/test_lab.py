"""CPython reference regression of the same model loaded in WASM."""
from pathlib import Path
import math
ns={}
for p in ("v215/quantum.py","v219/qasm3.py","v228/compiler.py","v231/lab_backend.py"):
    exec(Path(p).read_text(),ns)
Q=ns["QuantumProgram"];report=ns["lab_report"];compile_qasm=ns["compile_qasm"]
def near(a,b):assert abs(a-b)<1e-10,(a,b)
q=Q(2);q.h(0);q.cnot(0,1);q.measure(0);q.measure(1)
r=report(q,1024,7)
near(r["states"][0][4],0.5);near(r["states"][3][4],0.5)
near(r["entanglement"]["concurrence"],1);near(r["entanglement"]["bell_fidelity"],1)
near(r["entanglement"]["xx"],1);near(r["entanglement"]["zz"],1)
assert r["trace"]["events"]==70 and r["trace"]["profile_count"]==22 and r["trace"]["pulse_count"]==10
assert [b["ticks"] for b in r["trace"]["blocks"]]==[160,168,160,168,960,160,168,168,160,160]
assert sum(x[2] for x in r["measurement"])==1024
assert r["measurement"]==report(q,1024,7)["measurement"]
q2=compile_qasm(Path("v228/bell.qasm").read_text()).program
assert report(q2,1024,7)["trace"]==r["trace"]
q=Q(12);q.h(0)
for i in range(1,12):q.cnot(0,i)
r=report(q,0)
near(r["norm"],1);near(r["states"][0][4],.5);near(r["states"][-1][4],.5)
assert not r["trace"]["available"] and len(r["states"])==4096
q=Q(3);q.x(0);q.x(1);q.toffoli(0,1,2)
r=report(q,0);near(r["states"][7][4],1);assert not r["trace"]["available"]
q=Q(2);q.h(0);q.measure(0)
r=report(q,0);assert len(r["measurement"])==2 and r["measured"]==[0]
near(r["measurement"][0][1],.5)
q=Q(1);q.ry(0,2048);q.rz(0,2048)
r=report(q,0);near(r["marginals"][0]["y"],1)
q.measure(0);q.x(0)
try:report(q)
except ValueError:pass
else:raise AssertionError("nonterminal measurement accepted")
print("PASS V2.31 numerical Bell/XX trace, GHZ12, Toffoli, partial measurement, Bloch and invalid circuit")
