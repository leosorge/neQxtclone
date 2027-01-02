"""Numerical browser-only model and V2.28 synthetic trace prediction.
Loaded after exact v215/quantum.py, v219/qasm3.py, v228/compiler.py.
No hardware, no timing claim between pulse blocks. User code runs in WASM.
"""
import math
import json

def _conj(z):
    return complex(z.real,-z.imag)

def _basis_label(i,n):
    return "".join("1" if (i>>b)&1 else "0" for b in range(n-1,-1,-1))

def _native_step(v,op):
    g=op[0]
    if g=="XX":
        _,a,b,t=op
        mask=(1<<a)|(1<<b)
        c=math.cos(math.pi*t/(2*PI))
        s=-1j*math.sin(math.pi*t/(2*PI))
        return [c*x+s*v[i^mask] for i,x in enumerate(v)]
    if g not in ("RX","RY","RZ"):
        raise ValueError("the numerical model accepts rotations and terminal measurements")
    _,q,t=op
    c=math.cos(math.pi*t/(2*PI))
    s=math.sin(math.pi*t/(2*PI))
    m=1<<q
    if g=="RX":
        return [c*x-1j*s*v[i^m] for i,x in enumerate(v)]
    if g=="RY":
        return [c*x+(s if i&m else -s)*v[i^m] for i,x in enumerate(v)]
    return [x*complex(c,s if i&m else -s) for i,x in enumerate(v)]

def _trace(program):
    # compile_plan is the exact V2.28 planner. Build the expected C-driver
    # transactions, not a new Verilator trace. No synthetic extension to q2..11.
    try:
        plan=compile_plan(program)
    except ValueError as e:
        return {"available":False,"reason":str(e),"blocks":[],"events":0}
    blocks=[]
    total=4  # one DDS init event per board, assuming a cold initial state
    for i,rec in enumerate(plan):
        kind,q,ticks,pa,pb=rec
        if kind==1:
            ch=2*q;hz=70000000+20000*q;amp=1000+10*q
            tones=[(ch,hz,0,amp),(ch+1,hz+1000,pa,amp)]
            label="rotazione";mask=3<<ch
        elif kind==2:
            tones=[(0,69999000,pa,1128),(1,70001000,pa,1128),
                   (2,70019000,pb,1128),(3,70021000,pb,1128)]
            label="XX";mask=15
        else:
            ch=2*q
            tones=[(ch,62000000,0,1000),(ch+1,63000000,0,1000)]
            label="SPAD";mask=3<<ch
        profiles=[]
        for ch,hz,phase,amp in tones:
            profiles.append({"channel":ch,"board":1,"hz":hz,"phase":phase,"amp":amp,
                "ftw":(hz*(1<<32))//1000000000,"asf":amp>>2,
                "stage_low":"0x%04X"%(0x9200+8*ch),"stage_high":"0x%04X"%(0x9204+8*ch),
                "rtio_profile":"0x9010","rtio_update":"0x9014"})
        events=[{"offset":0,"code":"0x9018","data":mask,"label":"mask on"}]
        if kind==3:
            events.append({"offset":32,"code":"0x9028","data":(q<<28)|ticks,"label":"SPAD start"})
        width=ticks+(32 if kind==3 else 0)
        events.append({"offset":width,"code":"0x9018","data":0,"label":"mask off"})
        total+=2*len(profiles)+len(events)
        blocks.append({"index":i+1,"kind":kind,"label":label,"ion":q,"ticks":width,
           "mask":mask,"profiles":profiles,"edges":events})
    return {"available":True,"blocks":blocks,"events":total,"init_events":4,
            "profile_count":sum(len(b["profiles"]) for b in blocks),
            "pulse_count":len(blocks)}

def _sample(dist,shots,seed):
    # Deterministic pseudo-random samples, not detector data.
    cdf=[];acc=0.0
    for p in dist:
        acc+=p;cdf.append(acc)
    out=[0]*len(dist)
    x=seed&0xffffffff
    for j in range(shots):
        x=(1664525*x+1013904223)&0xffffffff
        u=x/4294967296.0*acc
        lo=0;hi=len(cdf)-1
        while lo<hi:
            mid=(lo+hi)//2
            if u<cdf[mid]:hi=mid
            else:lo=mid+1
        out[lo]+=1
    return out

def lab_report(program,shots=1024,seed=1):
    if not isinstance(program,QuantumProgram):
        raise ValueError("assign a QuantumProgram to q")
    if type(shots) is not int or not 0<=shots<=10000:
        raise ValueError("shots must be 0..10000")
    if type(seed) is not int or not 0<=seed<=0xffffffff:
        raise ValueError("seed must be 0..4294967295")
    n=program.n
    ops=program.native()
    v=[0j]*(1<<n);v[0]=1+0j
    measured=[]
    native=[]
    for op in ops:
        if op[0]=="MEASURE":
            if op[1] in measured:raise ValueError("repeated terminal measurement")
            measured.append(op[1])
        else:
            if measured:raise ValueError("only terminal measurement is supported")
            v=_native_step(v,op)
        native.append(list(op))
    p=[z.real*z.real+z.imag*z.imag for z in v]
    norm=sum(p)
    # List every basis state; UI sorts and filters, CSV preserves full vector.
    states=[[i,_basis_label(i,n),z.real,z.imag,p[i]] for i,z in enumerate(v)]
    marginals=[]
    for q in range(n):
        m=1<<q
        p1=sum(p[i] for i in range(len(p)) if i&m)
        coherence=sum(v[i]*_conj(v[i|m]) for i in range(len(v)) if not i&m)
        purity=(1-p1)**2+p1*p1+2*abs(coherence)**2
        marginals.append({"ion":q,"p1":p1,"x":2*coherence.real,"y":-2*coherence.imag,"z":1-2*p1,"purity":purity})
    axes=sorted(measured) if measured else list(range(n))
    dist=[0.0]*(1<<len(axes))
    for i,pr in enumerate(p):
        j=0
        for bit,q in enumerate(axes):
            j|=((i>>q)&1)<<bit
        dist[j]+=pr
    counts=_sample(dist,shots,seed)
    measurement=[[_basis_label(i,len(axes)),pr,counts[i]] for i,pr in enumerate(dist)]
    # Only for a two-qubit pure state; no physical witness or mixed-state claim.
    ent=None
    if n==2:
        a,b,c,d=v
        ent={"concurrence":2*abs(a*d-b*c),
             "bell_fidelity":abs(a+d)**2/2,
             "xx":2*(_conj(a)*d+_conj(b)*c).real,
             "zz":p[0]+p[3]-p[1]-p[2]}
    return {"n":n,"native":native,"states":states,"norm":norm,
            "marginals":marginals,"measurement":measurement,"measured":axes,
            "explicit_measure":bool(measured),"shots":shots,"seed":seed,
            "entanglement":ent,"trace":_trace(program)}
