"""Independent observation of logical ion selection, DDS routing and synthetic readout."""
import ast,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v232.verify import parse,rows
folder=Path(sys.argv[1]);fixture=sys.argv[2]
r=parse(folder)
r["schema"]="neqxt.v233.observed.v1"
r["test"]=fixture
r["ion_pulses"]=[dict(ion_mask=int(m),start_tick=int(t),duration_ticks=int(w)) for m,t,w in rows(folder/"ion_pulses.tsv")]
r["readouts"]=[dict(ion=int(q),count=int(c),tick=int(t)) for q,c,t in rows(folder/"readout.tsv")]
matches=re.findall(r"^NQ33_COUNTS (\([^\r\n]*\))$",r["uart"],re.M)
r["counts"]=list(ast.literal_eval(matches[-1])) if matches else None
s=r["summary"]
assert s["uart_error"]==0 and s["interlock_latched"]==1 and s["dc_rows"]==16 and s["ldac"]==1
assert len(r["ion_pulses"])==len(r["pulses"])
assert [(p["start_tick"],p["duration_ticks"]) for p in r["ion_pulses"]]==[(p["start_tick"],p["duration_ticks"]) for p in r["pulses"]]
assert r["readouts"][0]["ion"]==3 and r["readouts"][0]["count"]==4 # legacy boot read, not guest
if fixture in ("unsupported_pair","invalid_ion","repeated_readout"):
    assert s["status"]=="REJECT" and s["events"]==4 and not r["pulses"] and not r["profiles"] and len(r["readouts"])==1
    assert "ValueError" in r["uart"]
else:
    # Manually specified reference for the two new 12-ion tests.
    if fixture=="all12":
        order=[0,6,1,7,2,8,3,9,4,10,5,11]
        plan=[(1,q,max(80,(1024+256*q)*(320+16*q)//4096),(128*q-1024*(q+1))%65536,0) for q in order]
        plan += [(3,q,128,0,0) for q in order[::-1]]
    elif fixture=="only11":
        plan=[(1,11,248,50560,0),(3,11,128,0,0)]
    else:
        # Keep previous independent Bell / QASM fixture plan, unchanged logical compiler.
        ns={}
        for p in ("v215/quantum.py","v219/qasm3.py","v228/compiler.py",f"v233/examples/{fixture}.py"):
            exec(Path(p).read_text(),ns)
        plan=ns["compile_plan"](ns["q"])
    profiles=[];pulses=[];ion_pulses=[];readouts=[];counts=[0]*12;events=8
    def profile(ch,hz,phase,amp):
        profiles.append((1+ch//4,ch%4,hz*(1<<32)//1000000000,phase,amp>>2))
    for k,q,t,pa,pb in plan:
        ch=2*(q%6)
        if k==1:
            hz=70000000+20000*q;amp=1000+10*q
            profile(ch,hz,0,amp);profile(ch+1,hz+1000,pa,amp)
            pulses.append((3<<ch,t));ion_pulses.append((1<<q,t));events+=7
        elif k==2:
            for c,hz,ph in [(0,69999000,pa),(1,70001000,pa),(2,70019000,pb),(3,70021000,pb)]:
                profile(c,hz,ph,1128)
            pulses.append((15,t));ion_pulses.append((3,t));events+=11
        else:
            profile(ch,62000000,0,1000);profile(ch+1,63000000,0,1000)
            pulses.append((3<<ch,t+32));ion_pulses.append((1<<q,t+32));events+=8
            readouts.append((q,q+1));counts[q]=q+1
    assert s["status"]=="PASS" and s["verified"]==16 and s["events"]==events,(s,events)
    assert [(p["board"],p["channel"],p["ftw"],p["phase"],p["asf"]) for p in r["profiles"]]==profiles
    assert [(p["mask"],p["duration_ticks"]) for p in r["pulses"]]==pulses
    assert [(p["ion_mask"],p["duration_ticks"]) for p in r["ion_pulses"]]==ion_pulses
    assert [(p["ion"],p["count"]) for p in r["readouts"][1:]]==readouts,r["readouts"]
    assert r["counts"]==counts,(r["counts"],counts)
    assert fixture.upper()+"_USER" in r["uart"]
    assert all(b["start_tick"]>=a["start_tick"]+a["duration_ticks"] for a,b in zip(r["pulses"],r["pulses"][1:]))
r["verified_against_fixture"]=True
(folder/"observed.json").write_text(json.dumps(r,indent=2)+"\n")
print("PASS V233",fixture,s["status"],"counts",r["counts"],"events",s["events"])
