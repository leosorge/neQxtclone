"""Independent complex-amplitude reference; no numerical package needed.
Checks a single global phase over every basis column, not just truth tables.
"""
from quantum import QuantumProgram, PI
import math, cmath
EPS=1e-10
def native(ops,n,v):
    v=list(v)
    for op in ops:
        g=op[0]
        if g=="XX":
            _,a,b,t=op
            flip=(1<<a)|(1<<b)
            c=math.cos(math.pi*t/(2*PI))
            s=-1j*math.sin(math.pi*t/(2*PI))
            v=[c*x+s*v[i^flip] for i,x in enumerate(v)]
        elif g in ("RX","RY","RZ"):
            _,q,t=op
            c=math.cos(math.pi*t/(2*PI))
            s=math.sin(math.pi*t/(2*PI))
            mask=1<<q
            if g=="RX":
                v=[c*x-1j*s*v[i^mask] for i,x in enumerate(v)]
            elif g=="RY":
                v=[c*x+(s if i&mask else -s)*v[i^mask] for i,x in enumerate(v)]
            else:
                v=[x*cmath.exp((1j if i&mask else -1j)*math.pi*t/(2*PI)) for i,x in enumerate(v)]
        else:
            raise ValueError("not a unitary instruction")
    return v
def basis(n,i):
    v=[0j]*(1<<n);v[i]=1;return v
def pauli(n,q,i,g):
    v=basis(n,i)
    if g=="Z": return [x*(-1 if i&(1<<q) else 1) for x in v]
    v=basis(n,i^(1<<q))
    if g=="Y":v=[x*(-1j if i&(1<<q) else 1j) for x in v]
    return v
def check(name,n,builder,expected):
    q=QuantumProgram(n);builder(q);ops=q.native()
    phase=None;err=0
    for i in range(1<<n):
        out=native(ops,n,basis(n,i));ref=expected(i)
        if phase is None:
            pivot=next(k for k,x in enumerate(ref) if abs(x)>EPS)
            phase=out[pivot]/ref[pivot]
            assert abs(abs(phase)-1)<EPS
        err=max(err,max(abs(x-phase*y) for x,y in zip(out,ref)))
    assert err<EPS,(name,err)
    print(f"PASS {name}: {len(ops)} native ops; {1<<n} basis columns; max error {err:.3g}")
    return err
def hadamard(i):
    a=1/math.sqrt(2)
    return [a,a if i==0 else -a]
checks=[]
for g in ("X","Y","Z"):
    checks.append(check(g,1,lambda q,g=g:getattr(q,g.lower())(0),lambda i,g=g:pauli(1,0,i,g)))
checks.append(check("H",1,lambda q:q.h(0),hadamard))
checks.append(check("CNOT",2,lambda q:q.cnot(0,1),lambda i:basis(2,i^ (2 if i&1 else 0))))
checks.append(check("Toffoli",3,lambda q:q.toffoli(0,1,2),lambda i:basis(3,i^(4 if i&3==3 else 0))))
# Non-adjacent qubits and reverse control orientation.
checks.append(check("CNOT 2->0",3,lambda q:q.cnot(2,0),lambda i:basis(3,i^(1 if i&4 else 0))))
checks.append(check("Toffoli 2,0->1",3,lambda q:q.toffoli(2,0,1),lambda i:basis(3,i^(2 if i&5==5 else 0))))
q=QuantumProgram(2);q.h(0);q.cnot(0,1)
bell=native(q.native(),2,basis(2,0))
ph=bell[0]*math.sqrt(2)
assert abs(abs(ph)-1)<EPS and max(abs(x-y) for x,y in zip(bell,[ph/math.sqrt(2),0,0,ph/math.sqrt(2)]))<EPS
print("PASS Bell: coherent |00> + |11>, 13 native ops")
q=QuantumProgram(12);q.h(0)
for i in range(1,12):q.cnot(0,i)
out=native(q.native(),12,basis(12,0))
phase=out[0]*math.sqrt(2)
ref=[0j]*4096;ref[0]=ref[-1]=phase/math.sqrt(2)
err=max(abs(x-y) for x,y in zip(out,ref))
assert abs(abs(phase)-1)<EPS and err<EPS
print(f"PASS GHZ12: {len(q.native())} native ops; 4096 amplitudes; P(0)={abs(out[0])**2:.9f} P(4095)={abs(out[-1])**2:.9f}; max error {err:.3g}")
# Target regression also runs as ordinary Python before cross compilation.
ns={}
exec(open("v215/quantum.py").read(),ns)
ns["result"]=lambda n: None if n==215 else (_ for _ in ()).throw(AssertionError(n))
exec(open("v215/test_target.py").read(),ns)
print(f"PASS HOST quantum compiler, worst unitary error {max(checks):.3g}")
