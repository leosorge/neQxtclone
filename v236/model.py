"""Reconstruct n-spin state from observed DDS and RTIO (not readout counts).
Compare output distributions to independent analytical GHZ predictions.
The local Z frame may differ from the logical state but terminal Z populations
after embedded analysis pulses are invariant. All constants are synthetic.
"""
import cmath as c, math as m
PI=m.pi
def ftw(hz):return hz*(1<<32)//1000000000
def rotate(state,n,angle,axes):
    # All axes are equatorial. Basis order q0 most significant.
    flips=sum(1<<(n-1-q) for q,p in axes)
    phase=[(1<<(n-1-q),p) for q,p in axes]
    co=m.cos(angle/2);si=-1j*m.sin(angle/2)
    out=[0j]*len(state)
    for i,a in enumerate(state):
        if not a:continue
        out[i]+=co*a
        out[i^flips]+=si*a*c.exp(1j*sum(-p if i&bit else p for bit,p in phase))
    return out
def reconstruct(r,n):
    state=[1+0j]+[0j]*((1<<n)-1);offset=0;measured=[]
    assert len(r["ion_pulses"])==len(r["pulses"])
    for p,ip in zip(r["pulses"],r["ion_pulses"]):
        ions=[q for q in range(n) if ip["ion_mask"]&(1<<q)]
        assert len(ions) in (1,2) and ip["ion_mask"]==sum(1<<q for q in ions)
        # DDS writes occur in logical ion order, even when board order is reversed.
        ps=r["profiles"][offset:offset+2*len(ions)];offset+=len(ps)
        assert len(ps)==2*len(ions)
        assert p["mask"]==sum(3<<(2*(q%6)) for q in ions)
        for i,q in enumerate(ions):
            ch=2*(q%6)
            for k,raw in enumerate(ps[2*i:2*i+2]):
                w=int(raw["word_hex"],16)
                assert raw["board"]==1+ch//4 and raw["channel"]==ch%4+k
                assert raw["ftw"]==w&0xffffffff and raw["phase"]==(w>>32)&65535
        width=p["duration_ticks"]
        if len(ions)==1 and [x["ftw"] for x in ps]==[ftw(62000000),ftw(63000000)]:
            assert width==160;measured+=ions;continue
        assert not measured
        if len(ions)==1:
            q=ions[0];hz=70000000+20000*q
            assert [x["ftw"] for x in ps]==[ftw(hz),ftw(hz+1000)] and ps[0]["phase"]==0
            axes=[(q,(ps[1]["phase"]-128*q)*2*PI/65536)]
            angle=width*PI/(320+16*q)
        else:
            assert ions[0]%6!=ions[1]%6
            axes=[]
            for i,q in enumerate(ions):
                hz=70000000+20000*q;u,v=ps[2*i:2*i+2]
                assert [u["ftw"],v["ftw"]]==[ftw(hz-1000),ftw(hz+1000)] and u["phase"]==v["phase"]
                axes.append((q,(u["phase"]-128*q)*2*PI/65536))
            angle=width*PI/1920
        state=rotate(state,n,angle,axes)
    assert offset==len(r["profiles"]) and measured==list(range(n))
    return [abs(a)**2 for a in state]
def verify_distribution(name,p):
    n=(len(p)-1).bit_length();assert len(p)==1<<n
    basis=name.rsplit("_",1)[1]
    even=sum(v for i,v in enumerate(p) if bin(i).count("1")%2==0)
    odd=sum(p)-even;corr=even-odd
    pop=p[0]+p[-1]
    neg=name in ("ghz12_yyx","ghz12_minus_x")
    if basis=="z":expected=[.5 if i in (0,len(p)-1) else 0 for i in range(len(p))]
    else:expected=[2/len(p) if (bin(i).count("1")%2==int(neg)) else 0 for i in range(len(p))]
    err=max(abs(a-b) for a,b in zip(p,expected))
    assert abs(sum(p)-1)<1e-10 and err<1e-10,(name,err,pop,corr)
    return dict(n=n,basis=basis,parity=corr,endpoint_population=pop,max_probability_error=err,probabilities=p,scope="ideal model from observed DDS/RTIO, not photon measurements")
