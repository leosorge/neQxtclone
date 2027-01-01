"""V2.17 fixture-only continuous RTIO timeline planner. Not a calibrated pulse compiler.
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
def sequence_plan(program, calibration):
    # Virtual Z bookkeeping: logical state = Rz(frame) times physical state.
    # An equatorial pulse at desired phase phi therefore uses phi-frame.
    c=validate_calibration(calibration)
    frames=[0]*program.n
    for op in program.native():
        g=op[0]
        e=_batch()
        if g=="LOAD":
            _add(e,RF,0,1)
            code,f0,f1,width=c["load"]
            _add(e,OVEN_CODE,0,code)
            _add(e,OVEN,0,1)
            _tone(e,0,f0,0,1000)
            _tone(e,1,f1,0,1000)
            _pulse(e,3,width)
            _add(e,OVEN,0,0)
        elif g=="COOL":
            if op[1]=="doppler":
                f0,f1,width=c["doppler"]
                _tone(e,0,f0,0,1000)
                _tone(e,1,f1,0,1000)
                _pulse(e,3,width)
            else:
                f0,f1,f2,width=c["sideband"]
                _tone(e,0,f0,0,1000)
                _tone(e,1,f1,0,1000)
                _tone(e,2,f2,0,1000)
                _pulse(e,7,width)
        elif g=="PREPARE_ZERO":
            f0,f1,width=c["prepare"]
            _tone(e,0,f0,0,1000)
            _tone(e,1,f1,0,1000)
            _pulse(e,3,width)
            frames=[0]*program.n
        elif g=="SHUTTLE":
            if op[2] not in ("logic","readout"):
                raise ValueError("fixture zone not mapped")
            # Two frames, two channels changed; other 46 staged codes kept.
            # Codes are synthetic; no claim that an ion follows this profile.
            first,second=c["dc"][op[2]]
            _add(e,DC_STAGE,0,first[0])
            _add(e,DC_STAGE,1,first[1])
            _add(e,DC_COMMIT,0,1)
            _add(e,DC_STAGE,0,second[0],320)
            _add(e,DC_STAGE,1,second[1])
            _add(e,DC_COMMIT,0,1)
        elif g=="RZ":
            q,a=op[1],op[2]
            frames[q]=(frames[q]+8*a)&65535
        elif g=="RX" or g=="RY":
            q,a=op[1],op[2]
            if a:
                f0,f1,amp,pi_ticks,offset=c["single"][q]
                ph=(offset+(16384 if g=="RY" else 0)-frames[q]+(32768 if a<0 else 0))&65535
                _tone(e,0,f0,0,amp)
                _tone(e,1,f1,ph,amp)
                # Synthetic width, not a Rabi calibration.
                _pulse(e,3,max(80,abs(a)*pi_ticks//FIXTURE_PI))
        elif g=="XX":
            q,r,a=op[1],op[2],op[3]
            if a:
                if q>r: q,r=r,q
                f0,f1,f2,f3,amp,pi2_ticks,oa,ob=c["pair"][(q,r)]
                pa=(oa-frames[q]+(32768 if a<0 else 0))&65535
                pb=(ob-frames[r])&65535
                _tone(e,0,f0,pa,amp)
                _tone(e,1,f1,pa,amp)
                _tone(e,2,f2,pb,amp)
                _tone(e,3,f3,pb,amp)
                _pulse(e,15,max(80,abs(a)*pi2_ticks//(FIXTURE_PI//2)))
        elif g=="MEASURE":
            f0,f1,_=c["doppler"]
            width,threshold=c["spad"][op[1]]
            _tone(e,0,f0,0,1000)
            _tone(e,1,f1,0,1000)
            _add(e,SPAD_ION,0,op[1])
            _add(e,SPAD_WINDOW,0,width)
            _add(e,SPAD_THRESHOLD,0,threshold)
            _add(e,MASK,0,3)
            _add(e,SPAD_START,0,1)
            _add(e,MASK,0,0,width)
        else:
            raise ValueError("unknown instruction")
        if len(e)>14:
            raise ValueError("fixture batch capacity")
        yield (op,tuple(e))

def compile_timeline(program,calibration):
    events=[]
    blocks=0
    virtual=0
    start=0
    for op,e in sequence_plan(program,calibration):
        if op[0]=="RZ":
            virtual+=1
        if e:
            blocks+=1
            for t,k,ch,v in e:
                if t>10000: raise ValueError("block duration limit")
                events.append((start+t,k,ch,v))
            start=events[-1][0]+calibration["gap"]
    if not events or len(events)>192 or events[-1][0]>2000000:
        raise ValueError("timeline capacity")
    return (tuple(events),blocks,virtual)

def sequence_summary(program):
    events,b,v=compile_timeline(program,fixture_calibration())
    return (b,len(events),v,events[-1][0])
