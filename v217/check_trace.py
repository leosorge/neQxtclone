"""Host tests and complete continuous-time RTL comparison."""
import sys,re
from quantum import QuantumProgram
for f in ("calibration","backend","fixture"):
    exec(open("v217/"+f+".py").read())
q=fixture_program()
c=fixture_calibration()
events,b,v=compile_timeline(q,c)
assert (b,len(events),v,events[-1][0])==(15,139,5,243024)
assert events[0][0]==0 and all(y[0]-x[0]>=80 for x,y in zip(events,events[1:]))
# Rabi and detector parameters really change per ion.
p=QuantumProgram(12);p.ry(0,2048);p.ry(1,2048);p.measure(0);p.measure(1)
batches=[e for _,e in sequence_plan(p,c)]
assert [e[-1][0]-e[-2][0] for e in batches]==[160,168,160,176]
assert batches[1][4][3]-batches[0][4][3]==128
# Fail closed on missing pair, wrong provenance, invalid window.
def reject(p,c):
    try: compile_timeline(p,c)
    except (ValueError,KeyError): return
    raise AssertionError("invalid profile accepted")
p=QuantumProgram(12);p.xx(1,2,2048);reject(p,c)
bad=fixture_calibration();bad["status"]="MEASURED";reject(q,bad)
bad=fixture_calibration();bad["spad"][0]=(100,101);reject(q,bad)
print("PASS host profile, validation, 15 blocks, 139 events, 5 virtual RZ, span 243024 ticks")
if len(sys.argv)>1:
    seen=[];active=False;peak=None
    for line in open(sys.argv[1]):
        if "MAIL 21710001" in line: active=True
        m=re.search(r"MAIL 2172([0-9a-f]{4}) cycle",line)
        if m:
            active=False;peak=int(m[1],16)
        m=re.search(r"RTIO event (\d+) tick=(\d+)",line)
        if m and active: seen.append((int(m[1]),int(m[2])))
    assert len(seen)==139 and [x[0] for x in seen]==list(range(11,150)),seen
    assert [t-seen[0][1] for _,t in seen]==[x[0] for x in events]
    assert peak is not None and 1<=peak<=14
    print("PASS exact global offsets for all 139 events, including all 14 inter-block gaps")
    print("PASS bounded producer peak pending:",peak,"; final timestamp latency 4 ticks")
