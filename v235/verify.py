"""Independent native-op reference vs actual SPI words, masks, timing and readout."""
import ast,json,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v232.verify import parse,rows
from v234.spin import rotate,probabilities,parity,PI
folder=Path(sys.argv[1]);fixture=sys.argv[2];r=parse(folder)
# Same observed format as V2.33, new version indicated independently.
r.update(schema="neqxt.v233.observed.v1",test=fixture,protocol_version="V2.35")
r["ion_pulses"]=[dict(ion_mask=int(m),start_tick=int(t),duration_ticks=int(w)) for m,t,w in rows(folder/"ion_pulses.tsv")]
r["readouts"]=[dict(ion=int(q),count=int(c),tick=int(t)) for q,c,t in rows(folder/"readout.tsv")]
matches=re.findall(r"^NQ33_COUNTS (\([^\r\n]*\))$",r["uart"],re.M)
r["counts"]=list(ast.literal_eval(matches[-1])) if matches else None
s=r["summary"]
assert s["uart_error"]==0 and s["interlock_latched"]==1 and s["dc_rows"]==16 and s["ldac"]==1
assert len(r["ion_pulses"])==len(r["pulses"])
assert [(p["start_tick"],p["duration_ticks"]) for p in r["ion_pulses"]]==[(p["start_tick"],p["duration_ticks"]) for p in r["pulses"]]
assert r["readouts"][0]["ion"]==3 and r["readouts"][0]["count"]==4
r["xx_pairs"]=[]
if fixture in ("bad_pairs","repeated_readout"):
    assert s["status"]=="REJECT" and s["events"]==4 and not r["pulses"] and not r["profiles"] and len(r["readouts"])==1
    assert "ValueError" in r["uart"]
    if fixture=="bad_pairs":assert "SIX_COLLISIONS_REJECTED" in r["uart"]
else:
    ns={}
    for p in ("v215/quantum.py","v219/qasm3.py",f"v235/examples/{fixture}.py"):exec(Path(p).read_text(),ns)
    profiles=[];pulses=[];ion_pulses=[];readouts=[];counts=[0]*12;events=8;frames=[0]*12
    def profile(ch,hz,phase,amp):
        profiles.append((1+ch//4,ch%4,hz*(1<<32)//1000000000,phase%65536,amp//4))
    def pulse(ions,width):
        mask=sum(3<<(2*(q%6)) for q in ions)
        pulses.append((mask,width));ion_pulses.append((sum(1<<q for q in ions),width))
    for op in ns["q"].native():
        g=op[0];q=op[1];ch=2*(q%6)
        if g=="RZ":frames[q]+=8*op[2]
        elif g in ("RX","RY") and op[2]:
            a=op[2];freq=70000000+20000*q;amp=1000+10*q
            profile(ch,freq,0,amp);profile(ch+1,freq+1000,128*q-frames[q]+(16384 if g=="RY" else 0)+(32768 if a<0 else 0),amp)
            pulse([q],max(80,abs(a)*(320+16*q)//4096));events+=7
        elif g=="XX" and op[3]:
            a,b=sorted(op[1:3]);angle=op[3];assert a%6!=b%6
            for index,i in enumerate((a,b)):
                freq=70000000+20000*i;phase=128*i-frames[i]+(32768 if index==0 and angle<0 else 0);c0=2*(i%6)
                profile(c0,freq-1000,phase,1128);profile(c0+1,freq+1000,phase,1128)
            pulse([a,b],max(80,abs(angle)*1920//4096));events+=11
        elif g=="MEASURE":
            profile(ch,62000000,0,1000);profile(ch+1,63000000,0,1000)
            pulse([q],160);events+=8;readouts.append((q,q+1));counts[q]=q+1
        else:assert g in ("XX","RX","RY")
    assert s["status"]=="PASS" and s["verified"]==16 and s["events"]==events,(s,events)
    assert [(p["board"],p["channel"],p["ftw"],p["phase"],p["asf"]) for p in r["profiles"]]==profiles
    assert [(p["mask"],p["duration_ticks"]) for p in r["pulses"]]==pulses
    assert [(p["ion_mask"],p["duration_ticks"]) for p in r["ion_pulses"]]==ion_pulses
    assert [(p["ion"],p["count"]) for p in r["readouts"][1:]]==readouts and r["counts"]==counts
    assert fixture.upper()+"_USER" in r["uart"]
    assert all(b["start_tick"]>=a["start_tick"]+a["duration_ticks"] for a,b in zip(r["pulses"],r["pulses"][1:]))
    # Derive pair coverage from observed logical masks (not from source list).
    for p in r["ion_pulses"]:
        ions=[q for q in range(12) if p["ion_mask"]&(1<<q)]
        if len(ions)==2:r["xx_pairs"].append(ions)
    if fixture.startswith("cross_"):
        # Independent effective-spin reconstruction for one cross-board,
        # reversed-input pair. Readout photons are NOT used.
        state=[1+0j,0j,0j,0j];n=0;seen=[]
        for p,ip in zip(r["pulses"],r["ion_pulses"]):
            ions=[q for q in (5,10) if ip["ion_mask"]&(1<<q)]
            assert ip["ion_mask"]==sum(1<<q for q in ions)
            ps=r["profiles"][n:n+2*len(ions)];n+=len(ps);w=p["duration_ticks"]
            if ps[0]["ftw"]==62000000*(1<<32)//1000000000:
                seen+=ions;continue
            if len(ions)==2:
                axes=[(i,(ps[2*i]["phase"]-128*q)*2*PI/65536) for i,q in enumerate(ions)]
                theta=w*PI/1920
            else:
                q=ions[0];axes=[((5,10).index(q),(ps[1]["phase"]-128*q)*2*PI/65536)]
                theta=w*PI/(320+16*q)
            state=rotate(state,theta,axes)
        assert n==len(r["profiles"]) and seen==[5,10]
        pp=probabilities(state);cor=parity(pp)
        assert abs(cor-(1 if fixture=="cross_zz" else -1))<1e-10
        r["model"]={"scope":"ideal spin predictions from observed DDS/RTIO, not SPAD measurements","probabilities":pp,"parity":cor}
r["verified_against_fixture"]=True
(folder/"observed.json").write_text(json.dumps(r,indent=2)+"\n")
print("PASS V235",fixture,s["status"],"pairs",r["xx_pairs"],"events",s["events"])
