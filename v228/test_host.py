from pathlib import Path
import runpy
ns={}
for p in ("v215/quantum.py","v219/qasm3.py","v228/compiler.py"):
    exec(Path(p).read_text(),ns)
Q=ns["QuantumProgram"]; compile_plan=ns["compile_plan"]
bell=ns["compile_qasm"](Path("v228/bell.qasm").read_text())
plan=compile_plan(bell.program)
print("Bell plan",plan)
def bad(q):
    try: compile_plan(q)
    except ValueError: return
    raise AssertionError("invalid accepted")
q=Q(3);q.toffoli(0,1,2);bad(q)
q=Q(2);q.measure(0);q.x(1);bad(q)
q=Q(2);q.measure(0);q.measure(0);bad(q)
q=Q(2);q.load();bad(q)
q=Q(2);q.rx(0,-4096);assert compile_plan(q)==((1,0,320,32768,0),)
q=Q(2);q.xx(1,0,2048);assert compile_plan(q)==((2,0,960,0,128),)
assert len(plan)==10 and sum(x[0]==1 for x in plan)==7 and sum(x[0]==2 for x in plan)==1
assert plan[-2:]==((3,0,128,0,0),(3,1,128,0,0))
print("PASS host fixture compiler, Bell, range, unmapped Toffoli and terminal measurement")
