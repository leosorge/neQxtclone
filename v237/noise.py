"""Exact Clifford/independent Pauli channel model for archived V2.36 traces.
No measured device parameters. Pauli errors sampled conceptually, not Monte Carlo.
"""
import math,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v236.model import reconstruct,verify_distribution,ftw
BASE="3d3c8b41c9a27fc78d3f8d13beee3b16330ca1dccb9acfe4b3a5305bba01d4cb"
SIM="54021b4b527ccb6dbe9686f2b288e02ad52b238589497f20b0a6706904ab9b33"
TICK=8e-9 # nominal RTL clock, not calibrated wall-clock time
SCENARIOS={
 "ideal":dict(p1=0,p2=0,t2_s=None,readout=0),
 "gate_only":dict(p1=.001,p2=.01,t2_s=None,readout=0),
 "dephasing_only":dict(p1=0,p2=0,t2_s=1.,readout=0),
 "readout_only":dict(p1=0,p2=0,t2_s=None,readout=.01),
 "optimistic":dict(p1=.0005,p2=.005,t2_s=10.,readout=.005),
 "reference":dict(p1=.001,p2=.01,t2_s=1.,readout=.01),
 "stress":dict(p1=.005,p2=.03,t2_s=.1,readout=.03),
}
def load_trace(root,name):
 r=json.loads((root/name/"observed.json").read_text())
 assert r["input"]["base_sha256"]==BASE and r["protection"]["simulator_sha256"]==SIM
 assert r["summary"]["status"]=="PASS" and r["verified_against_fixture"] and r["protection"]["status"]=="PASS"
 assert len(r["protection"]["boot_probes"])==7
 n=r["model"]["n"]
 # Re-validate full ideal distribution independently of noise code.
 ideal=verify_distribution(name,reconstruct(r,n))
 assert max(abs(a-b) for a,b in zip(ideal["probabilities"],r["model"]["probabilities"]))<1e-10
 gates=[];i=0;last=None;measure=[]
 for p,ip in zip(r["pulses"],r["ion_pulses"]):
    ions=[q for q in range(n) if ip["ion_mask"]>>q&1]
    ps=r["profiles"][i:i+2*len(ions)];i+=len(ps);w=p["duration_ticks"]
    if len(ions)==1 and ps[0]["ftw"]==ftw(62000000):
        measure.append(ions[0]);continue
    assert not measure
    px=pz=neg=0
    for j,q in enumerate(ions):
        raw=ps[1 if len(ions)==1 else 2*j]["phase"]
        phase=(raw-128*q)%65536
        assert phase%16384==0,(name,q,phase)
        k=phase//16384;bit=1<<(n-1-q)
        px|=bit
        if k%2:pz|=bit
        neg^=k//2
    den=320+16*ions[0] if len(ions)==1 else 1920
    assert 2*w%den==0,(name,w,den)
    turns=(2*w//den)%4
    start=p["start_tick"];end=start+w
    if last is None:last=start
    assert start>=last
    gates.append(dict(x=px,z=pz,neg=neg,turns=turns,width=w,elapsed=end-last,k=len(ions)))
    last=end
 assert i==len(r["profiles"]) and measure==list(range(n))
 return n,gates
def conjugate(x,z,sign,g):
 # Hermitian Pauli representation i^(popcount(x&z)) X^x Z^z.
 px,pz=g["x"],g["z"];turns=g["turns"]
 if ((px&z).bit_count()+(pz&x).bit_count())%2==0 or turns==0:return x,z,sign
 if turns==2:return x,z,-sign
 nx,nz=x^px,z^pz
 exp=((px&pz).bit_count()+(x&z).bit_count()+2*(pz&x).bit_count()-(nx&nz).bit_count()-1+2*g["neg"]+2*(turns//2))%4
 assert exp in (0,2)
 return nx,nz,sign*(-1 if exp else 1)
def valid_cfg(p):
 assert 0<=p["p1"]<=.75 and 0<=p["p2"]<=.9375 and 0<=p["readout"]<=.5
 assert p["t2_s"] is None or p["t2_s"]>0
def stats(n,gates,cfg,timing):
 """Propagate every initial stabilizer; each independent Pauli channel
 attenuates only affected stabilizers, retaining exact signs."""
 valid_cfg(cfg);assert timing in ("observed","pulse_only")
 a1=1-4*cfg["p1"]/3;a2=1-16*cfg["p2"]/15
 bz=1-2*cfg["readout"];size=1<<n
 factors=[]
 for g in gates:
    dt=g["elapsed" if timing=="observed" else "width"]*TICK
    deph=0 if cfg["t2_s"] is None else dt/cfg["t2_s"]
    factors.append((g,deph,a1 if g["k"]==1 else a2))
 intrinsic=ep=ep_report=parity=parity_report=0.;noiseless_parity=0;unique=set()
 for initial in range(size):
    x=0;z=initial;sign=1;w=1.
    for g,deph,a in factors:
        if deph:w*=math.exp(-deph*x.bit_count())
        x,z,sign=conjugate(x,z,sign,g)
        if (x|z)&g["x"]:w*=a
    # Fidelity to exact ideal compiled target at final gate (not measurement).
    intrinsic+=w;unique.add((x,z))
    if x==0 and z.bit_count()%2==0:
        ep+=sign*w;ep_report+=sign*w*bz**z.bit_count()
    if x==0 and z==size-1:
        parity+=sign*w;parity_report+=sign*w*bz**n;noiseless_parity+=sign
 assert len(unique)==size
 return dict(fidelity=intrinsic/size,p_endpoints=2*ep/size,p_endpoints_readout=2*ep_report/size,
             parity=parity,parity_readout=parity_report,ideal_parity=noiseless_parity)
def combine(n,gz,gx,cfg,timing):
 z=stats(n,gz,cfg,timing);x=stats(n,gx,cfg,timing)
 # Conservative witness uses actual separate analysis path and synthetic readout.
 # It is an apparent experimental witness, not a rigorous bound on preparation
 # under unknown/faulty basis changes. The model F uses the prep state directly.
 witness=z["p_endpoints_readout"]+(x["parity_readout"]-1)/2
 return dict(prep_fidelity=z["fidelity"],p_endpoints=z["p_endpoints"],p_endpoints_readout=z["p_endpoints_readout"],
             x_parity=x["parity"],x_parity_readout=x["parity_readout"],apparent_witness=witness,
             prep_schedule_ms=sum(g["elapsed"] for g in gz)*TICK*1000,
             x_schedule_ms=sum(g["elapsed"] for g in gx)*TICK*1000,
             prep_pulse_ms=sum(g["width"] for g in gz)*TICK*1000,
             x_pulse_ms=sum(g["width"] for g in gx)*TICK*1000)
def main(root,out):
 result=dict(schema="neqxt.v237.noise.v1",scope="hypothetical independent Pauli channels on archived V2.36 observed digital traces; no physical calibration",base_sha256=BASE,simulator_sha256=SIM,parameters=SCENARIOS,results={},sweep=[],threshold=.5)
 for n in (3,6,12):
    nz,gz=load_trace(root,f"ghz{n}_z");nx,gx=load_trace(root,f"ghz{n}_x");assert nz==nx==n
    # Same prep unitary patterns (the timing can differ).
    assert [{k:v for k,v in g.items() if k!="elapsed"} for g in gz]==[{k:v for k,v in g.items() if k!="elapsed"} for g in gx[:len(gz)]]
    result["results"][str(n)]={}
    for name,p in SCENARIOS.items():
        modes={t:combine(n,gz,gx,p,t) for t in ("observed","pulse_only")}
        for x in modes.values():
            assert -1e-10<=x["prep_fidelity"]<=1+1e-10 and -1e-10<=x["p_endpoints_readout"]<=1+1e-10 and abs(x["x_parity_readout"])<=1+1e-10
            if name=="ideal":assert all(abs(x[k]-1)<1e-10 for k in ("prep_fidelity","p_endpoints","x_parity","apparent_witness"))
            if name=="readout_only":
                e=p["readout"];assert abs(x["prep_fidelity"]-1)<1e-10
                assert abs(x["p_endpoints_readout"]-((1-e)**n+e**n))<1e-10
                assert abs(x["x_parity_readout"]-(1-2*e)**n)<1e-10
        result["results"][str(n)][name]=modes
    if n==12:
        for t2 in (.01,.02,.05,.1,.2,.5,1.,2.,5.,10.,20.,None):
            p={**SCENARIOS["reference"],"t2_s":t2}
            result["sweep"].append(dict(t2_s=t2,**{t:combine(n,gz,gx,p,t) for t in ("observed","pulse_only")}))
        # sign controls with exact ideal and noisy parity
        for name in ("ghz12_yyx","ghz12_minus_x"):
            _,g=load_trace(root,name)
            zero=stats(n,g,SCENARIOS["ideal"],"observed");noisy=stats(n,g,SCENARIOS["reference"],"observed")
            assert abs(zero["parity"]+1)<1e-10 and noisy["parity_readout"]<0
            result.setdefault("sign_controls",{})[name]=dict(ideal=zero["parity"],reference=noisy["parity_readout"])
    # monotonic in the three ordered combined scenarios
    for timing in ("observed","pulse_only"):
        v=[result["results"][str(n)][k][timing]["prep_fidelity"] for k in ("optimistic","reference","stress")]
        assert v[0]>=v[1]>=v[2]
 result["status"]="PASS"
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+"\n")
 print("PASS V237: 3 sizes, 7 scenarios, 2 timing models, 12-point T2 sweep and sign controls")
 for n,r in result["results"].items():print(n, r["reference"]["observed"])
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
