"""Synthetic fixture compiler V2.28: two addressed ions, four DDS tones.
No physical calibration, no real actuator API. Integer angles pi/4096.
A plan record is (kind, ion, ticks, phase_a, phase_b).
kind 1: single rotation; 2: XX(0,1); 3: terminal SPAD read.
"""
MAX_PLAN=64
def compile_plan(program):
    frames=[0]*program.n
    plan=[]
    measured=[]
    for op in program.native():
        g=op[0]
        if g=="MEASURE":
            q=op[1]
            if q>1 or q in measured:
                raise ValueError("unmapped/repeated readout")
            measured.append(q)
            plan.append((3,q,128,0,0))
        else:
            if measured:
                raise ValueError("terminal readout only")
            if g=="RZ":
                q,a=op[1:]
                frames[q]=(frames[q]+8*a)&65535
            elif g in ("RX","RY"):
                q,a=op[1:]
                if q>1:
                    raise ValueError("unmapped single-ion fixture")
                if a:
                    ph=(q*128+(16384 if g=="RY" else 0)-frames[q]+(32768 if a<0 else 0))&65535
                    plan.append((1,q,max(80,abs(a)*(320+16*q)//4096),ph,0))
            elif g=="XX":
                q,r,a=op[1:]
                if (q,r) not in ((0,1),(1,0)):
                    raise ValueError("unmapped XX pair")
                if a:
                    pa=(-frames[0]+(32768 if a<0 else 0))&65535
                    pb=(128-frames[1])&65535
                    plan.append((2,0,max(80,abs(a)*960//2048),pa,pb))
            else:
                raise ValueError("unsupported experiment stage")
        if len(plan)>MAX_PLAN:
            raise ValueError("plan capacity")
    if not plan:
        raise ValueError("empty physical plan")
    return tuple(plan)
