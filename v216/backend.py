"""V2.16 fixture-only RTIO sequence planner. Not a calibrated pulse compiler.
Every numeric value is an invented digital test code/time, never a physical setting.
"""
MASK,FREQ,PHASE,AMP,RF,OVEN_CODE,OVEN,DC_STAGE,DC_COMMIT,SPAD_ION,SPAD_WINDOW,SPAD_THRESHOLD,SPAD_START=range(13)
STEP=80
FIXTURE_PI=4096
def _batch():
    return []
def _add(e,kind,ch,val,delay=STEP):
    t=e[-1][0]+delay if e else 0
    e.append((t,kind,ch,val))
def _tone(e,ch,hz,ph,amp):
    _add(e,FREQ,ch,hz)
    _add(e,PHASE,ch,ph)
    _add(e,AMP,ch,amp)
def _pulse(e,mask,width):
    _add(e,MASK,0,mask)
    _add(e,MASK,0,0,width)
def sequence_plan(program):
    # Virtual Z bookkeeping: logical state = Rz(frame) times physical state.
    # An equatorial pulse at desired phase phi therefore uses phi-frame.
    frames=[0]*program.n
    for op in program.native():
        g=op[0]
        e=_batch()
        if g=="LOAD":
            _add(e,RF,0,1)
            _add(e,OVEN_CODE,0,1234)
            _add(e,OVEN,0,1)
            _tone(e,0,60000000,0,1000)
            _tone(e,1,61000000,0,1000)
            _pulse(e,3,480)
            _add(e,OVEN,0,0)
        elif g=="COOL":
            if op[1]=="doppler":
                _tone(e,0,62000000,0,1000)
                _tone(e,1,63000000,0,1000)
                _pulse(e,3,640)
            else:
                _tone(e,0,64000000,0,1000)
                _tone(e,1,65000000,0,1000)
                _tone(e,2,63000000,0,1000)
                _pulse(e,7,640)
        elif g=="PREPARE_ZERO":
            _tone(e,0,62000000,0,1000)
            _tone(e,1,63000000,0,1000)
            _pulse(e,3,400)
            frames=[0]*program.n
        elif g=="SHUTTLE":
            if op[2] not in ("logic","readout"):
                raise ValueError("fixture zone not mapped")
            # Two frames, two channels changed; other 46 staged codes kept.
            # Codes are synthetic; no claim that an ion follows this profile.
            b=42500 if op[2]=="logic" else 43000
            _add(e,DC_STAGE,0,b-100)
            _add(e,DC_STAGE,1,41100)
            _add(e,DC_COMMIT,0,1)
            _add(e,DC_STAGE,0,b,320)
            _add(e,DC_STAGE,1,41200)
            _add(e,DC_COMMIT,0,1)
        elif g=="RZ":
            q,a=op[1],op[2]
            frames[q]=(frames[q]+8*a)&65535
        elif g=="RX" or g=="RY":
            q,a=op[1],op[2]
            if a:
                ph=((16384 if g=="RY" else 0)-frames[q]+(32768 if a<0 else 0))&65535
                _tone(e,0,70000000,0,1000)
                _tone(e,1,70001000,ph,1000)
                # Synthetic width, not a Rabi calibration.
                _pulse(e,3,max(80,abs(a)*320//FIXTURE_PI))
        elif g=="XX":
            q,r,a=op[1],op[2],op[3]
            if a:
                pa=(-frames[q]+(32768 if a<0 else 0))&65535
                pb=(-frames[r])&65535
                amp=1000+abs(a)//16
                # Four RF tone slots: two red/blue pairs, logical target metadata only.
                # This does NOT specify optical detunings, calibrated phases or motional closure.
                _tone(e,0,69999000,pa,amp)
                _tone(e,1,70001000,pa,amp)
                _tone(e,2,69999000,pb,amp)
                _tone(e,3,70001000,pb,amp)
                _pulse(e,15,960)
        elif g=="MEASURE":
            _tone(e,0,62000000,0,1000)
            _tone(e,1,63000000,0,1000)
            _add(e,SPAD_ION,0,op[1])
            _add(e,SPAD_WINDOW,0,160)
            _add(e,SPAD_THRESHOLD,0,60)
            _add(e,MASK,0,3)
            _add(e,SPAD_START,0,1)
            _add(e,MASK,0,0,160)
        else:
            raise ValueError("unknown instruction")
        if len(e)>14:
            raise ValueError("fixture batch capacity")
        yield (op,tuple(e))

def sequence_summary(program):
    b=0
    n=0
    rz=0
    for op,e in sequence_plan(program):
        if e:
            b+=1
            n+=len(e)
        if op[0]=="RZ":
            rz+=1
    return (b,n,rz)
