"""Model predictions from verified observed profiles and pulses, never SPAD counts.
Basis order |00>, |01>, |10>, |11> (q0 most significant).
"""
import cmath as c, math as m, json, sys
from pathlib import Path
PI=m.pi
CASES={"bell_zz":1,"bell_xx":1,"bell_yy":-1,"ms_zz":1,"ms_xy":-1,
       "ms_yx":-1,"ms_negative_xy":1,"product_xx":0}
def rotate(s,theta,axes):
    # axes are (ion index, equatorial phase) or (index,None) for Z.
    out=[0j]*4
    for i,a in enumerate(s):
        j=i; z=1
        for q,p in axes:
            mask=2>>q; bit=bool(i&mask)
            if p is None: z*=(-1 if bit else 1)
            else:
                j^=mask; z*=c.exp(1j*p*(-1 if bit else 1))
        out[i]+=m.cos(theta/2)*a
        out[j]+=-1j*m.sin(theta/2)*z*a
    return out
def ftw(hz):return hz*(1<<32)//1000000000
def probabilities(s):return [abs(a)**2 for a in s]
def reconstruct(r):
    s=[1+0j,0j,0j,0j]; n=0; measurement=[]; gates=[]
    for p,ip in zip(r["pulses"],r["ion_pulses"]):
        mask=p["mask"]; w=p["duration_ticks"]; im=ip["ion_mask"]
        count=bin(mask).count("1"); ps=r["profiles"][n:n+count];n+=count
        assert len(ps)==count and all(x["board"]==1 for x in ps)
        assert [x["channel"] for x in ps]==[x for x in range(4) if mask&(1<<x)]
        for x in ps:
            word=int(x["word_hex"],16)
            assert x["ftw"]==word&0xffffffff and x["phase"]==(word>>32)&65535
        if [x["ftw"] for x in ps]==[ftw(62000000),ftw(63000000)]:
            q={1:0,2:1}[im]; assert mask==3<<(2*q) and w==160
            measurement.append(q);continue
        assert not measurement
        if im==3:
            assert mask==15 and count==4
            assert [x["ftw"] for x in ps]==list(map(ftw,(69999000,70001000,70019000,70021000)))
            assert ps[0]["phase"]==ps[1]["phase"] and ps[2]["phase"]==ps[3]["phase"]
            axes=[(0,ps[0]["phase"]*2*PI/65536),(1,(ps[2]["phase"]-128)*2*PI/65536)]
            theta=w*PI/1920
        else:
            q={1:0,2:1}[im]; hz=70000000+20000*q
            assert mask==3<<(2*q) and count==2 and ps[0]["phase"]==0
            assert [x["ftw"] for x in ps]==[ftw(hz),ftw(hz+1000)]
            axes=[(q,(ps[1]["phase"]-128*q)*2*PI/65536)]
            theta=w*PI/(320+16*q)
        s=rotate(s,theta,axes);gates.append(dict(ticks=w,theta_rad=theta,axes=axes))
    assert n==len(r["profiles"]) and measurement==[0,1]
    return probabilities(s),gates
def reference(name):
    ns={}
    for path in ("v215/quantum.py",f"v234/examples/{name}.py"):
        exec(Path(path).read_text(),ns)
    s=[1+0j,0j,0j,0j]
    for g,*args in ns["q"].native():
        if g=="MEASURE":continue
        theta=args[-1]*PI/4096
        axes=[(q,0) for q in args[:-1]] if g=="XX" else [(args[0],{"RX":0,"RY":PI/2,"RZ":None}[g])]
        s=rotate(s,theta,axes)
    return probabilities(s)
def parity(p):return p[0]+p[3]-p[1]-p[2]
def motion():
    # Dimensionless single-mode illustrative model: S=X0+X1,
    # H/hbar=g S(a exp(i delta t)+a^dagger exp(-i delta t)).
    # r=g/delta fixed at 1/4 by definition, not experimentally fitted.
    eig=[2,0,0,-2]
    target=[c.exp(-1j*PI/4*x)/2 for x in (1,-1,-1,1)]
    samples=[]
    for u in (.9,.95,1,1.05,1.1):
        alpha=.25*(1-c.exp(-2j*PI*u))
        phase=-(2*PI*u-m.sin(2*PI*u))/16
        for nb in (0,1,5):
            f=sum(target[i].conjugate()*c.exp(1j*phase*(a*a-b*b))*
                  m.exp(-.5*(2*nb+1)*abs(alpha)**2*(a-b)**2)*target[j]/4
                  for i,a in enumerate(eig) for j,b in enumerate(eig)).real
            assert -1e-10<=f<=1+1e-10
            if u==1:assert abs(f-1)<1e-10
            samples.append(dict(relative_time=u,nbar=nb,displacement_abs=abs(alpha),geometric_phase=phase,fidelity=f))
    return samples
def main(root):
    results={};bases=set();sims=set()
    for name,want in CASES.items():
        r=json.loads((root/f"v234-observed-{name}"/"observed.json").read_text())
        assert r["verified_against_fixture"] and r["summary"]["status"]=="PASS" and r["protection"]["status"]=="PASS"
        bases.add(r["input"]["base_sha256"]);sims.add(r["protection"]["simulator_sha256"])
        p,gates=reconstruct(r);ideal=reference(name)
        assert max(abs(a-b) for a,b in zip(p,ideal))<1e-10,(name,p,ideal)
        assert abs(sum(p)-1)<1e-10 and abs(parity(p)-want)<1e-10,(name,p)
        results[name]=dict(probabilities=p,reference=ideal,parity=parity(p),gates=gates,
                           cycles=r["summary"]["cycles"],dds_profiles=len(r["profiles"]),pulses=len(r["pulses"]),
                           synthetic_counts=r["counts"][:2])
    assert len(bases)==len(sims)==1
    e=lambda k:results[k]["parity"]
    bell=(1+e("bell_xx")-e("bell_yy")+e("bell_zz"))/4
    ms=(1-e("ms_xy")-e("ms_yx")+e("ms_zz"))/4
    assert bell>.5 and ms>.5
    report=dict(schema="neqxt.v234.model.v1",status="PASS",scope="ideal spin model from observed digital sequences; not measured ion entanglement",
                base_sha256=next(iter(bases)),simulator_sha256=next(iter(sims)),basis_order=["00","01","10","11"],
                cases=results,bell_fidelity=bell,ms_fidelity=ms,inseparable_threshold=.5,
                classical_mixture=dict(ZZ=1,XX=0,YY=0,XY=0,YX=0,fidelity=.5),motion_model=motion())
    (root/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PASS",len(results),"observed cases; ideal-state fidelities",bell,ms,"classical mixture 0.5")
if __name__=="__main__":main(Path(sys.argv[1]))
