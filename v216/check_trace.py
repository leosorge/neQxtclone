"""Check actual Verilator RTIO trace against the planner's relative timestamps."""
import sys,re
from quantum import QuantumProgram
from backend import sequence_plan,sequence_summary
exec(open("v216/fixture.py").read())
q=fixture_program()
expect=[(op,e) for op,e in sequence_plan(q) if e]
assert sequence_summary(q)==(15,139,5)
for op,e in expect:
    assert len(e)<=14 and e[0][0]==0
    assert all(e[i][0]-e[i-1][0]>=80 for i in range(1,len(e)))
    if op[0] in ("RX","RY","XX","LOAD","COOL","PREPARE_ZERO","MEASURE"):
        assert [x[1:] for x in e if x[1]==0][-1]==(0,0,0)
print("PASS host fixture plan: 15 batches, 139 events, 5 virtual RZ")
if len(sys.argv)>1:
    groups={}
    current=None
    delays=[]
    for line in open(sys.argv[1]):
        m=re.search(r"MAIL 2161([0-9a-f]{4}) cycle",line)
        if m:
            current=int(m[1],16)
            assert current not in groups
            groups[current]=[]
        d=re.search(r"MAIL 2162([0-9a-f]{4}) cycle",line)
        if d:
            x=int(d[1],16)
            delays.append(x if x<32768 else x-65536)
        if "MAIL 21300002" in line:
            current=None
        m=re.search(r"RTIO event (\d+) tick=(\d+)",line)
        if m and current is not None:groups[current].append(int(m[2]))
    assert len(groups)==len(expect),groups
    assert len(delays)==len(expect) and all(abs(x)<=8 for x in delays),delays
    assert len(set(delays))==1,delays
    print("PASS constant scheduler observation latency:",delays[0],"ticks")
    for i,(op,e) in enumerate(expect,1):
        times=groups[i]
        assert len(times)==len(e),(i,times,e)
        got=[t-times[0] for t in times]
        want=[row[0] for row in e]
        assert got==want,(i,got,want)
        print("PASS batch",i,op,"events",len(e),"offsets",got)
    print("PASS all 139 physical RTL scheduler event offsets match the synthetic plan")
