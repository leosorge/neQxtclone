"""Cross-check exact stabilizer attenuation against direct density evolution.
NumPy used ONLY in this independent small-n test.
"""
import itertools,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v237.noise import load_trace,stats,SCENARIOS,TICK
I=np.eye(2,dtype=complex)
X=np.array([[0,1],[1,0]],complex)
Y=np.array([[0,-1j],[1j,0]],complex)
Z=np.diag([1,-1]).astype(complex)
def tensor(ps):
 a=np.array([[1]],complex)
 for p in ps:a=np.kron(a,p)
 return a
def direct(n,gates,cfg,timing):
 d=1<<n;eye=np.eye(d,dtype=complex);rho=np.zeros((d,d),complex);rho[0,0]=1;target=rho.copy()
 zops=[tensor([Z if i==q else I for i in range(n)]) for q in range(n)]
 for g in gates:
    dt=g["elapsed" if timing=="observed" else "width"]*TICK
    e=0 if cfg["t2_s"] is None else (1-math.exp(-dt/cfg["t2_s"]))/2
    for p in zops:rho=(1-e)*rho+e*(p@rho@p)
    qbits=[1<<(n-1-q) for q in range(n)]
    pauli=tensor([Y if g["x"]&bit and g["z"]&bit else X if g["x"]&bit else Z if g["z"]&bit else I for bit in qbits])
    if g["neg"]:pauli=-pauli
    a=g["turns"]*math.pi/4
    u=math.cos(a)*eye-1j*math.sin(a)*pauli
    rho=u@rho@u.conj().T;target=u@target@u.conj().T
    local=[q for q,bit in enumerate(qbits) if g["x"]&bit]
    prob=cfg["p1" if len(local)==1 else "p2"]
    other=np.zeros_like(rho)
    for choices in itertools.product(range(4),repeat=len(local)):
        if not any(choices):continue
        mapping=dict(zip(local,choices));p=tensor([(I,X,Y,Z)[mapping.get(q,0)] for q in range(n)])
        other+=p@rho@p
    rho=(1-prob)*rho+prob*other/(4**len(local)-1)
 assert abs(np.trace(rho)-1)<1e-10 and np.max(np.abs(rho-rho.conj().T))<1e-10 and min(np.linalg.eigvalsh(rho))>-1e-10
 p=np.diag(rho).real;post=np.zeros(d)
 e=cfg["readout"]
 for a,v in enumerate(p):
    for b in range(d):
        h=(a^b).bit_count();post[b]+=v*e**h*(1-e)**(n-h)
 parity=lambda a:sum((-1)**i.bit_count()*v for i,v in enumerate(a))
 return dict(fidelity=float(np.trace(rho@target).real),p_endpoints=float(p[0]+p[-1]),p_endpoints_readout=float(post[0]+post[-1]),parity=float(parity(p)),parity_readout=float(parity(post)))
def main():
 root=Path(sys.argv[1]);count=0;worst=0
 for name in ("ghz3_z","ghz3_x"):
    n,g=load_trace(root,name)
    for cfg in SCENARIOS.values():
        for timing in ("observed","pulse_only"):
            a=stats(n,g,cfg,timing);b=direct(n,g,cfg,timing)
            err=max(abs(a[k]-v) for k,v in b.items());assert err<1e-10,(name,err,a,b)
            worst=max(worst,err);count+=1
 # Analytic two-ion depolarizing fidelity to the ideal Bell state.
 bell=[dict(x=3,z=0,neg=0,turns=1,width=960,elapsed=960,k=2)]
 for p in (0,.01,.1,.5):
    cfg=dict(p1=0,p2=p,t2_s=None,readout=0)
    assert abs(stats(2,bell,cfg,"observed")["fidelity"]-(1-4*p/5))<1e-12
 print("PASS independent density matrices",count,"cases; max absolute discrepancy",worst,"; 4 analytic Bell cases")
if __name__=="__main__":main()
