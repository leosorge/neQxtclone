"""Versioned DIGITAL TEST profile. No experimentally calibrated values."""
PROFILE_VERSION=217
def fixture_calibration():
    # tuple formats: single=(f0,f1,amp,pi_ticks,phase_offset),
    # pair=(red_a,blue_a,red_b,blue_b,amp,pi2_ticks,phase_a,phase_b)
    return {
        "version":PROFILE_VERSION, "status":"SYNTHETIC_ONLY",
        "clock_hz":125000000, "gap":16384,
        "single":{i:(70000000+i*20000,70001000+i*20000,1000+i*10,320+i*16,i*128) for i in range(12)},
        "pair":{(0,1):(69999000,70001000,70019000,70021000,1128,960,0,128)},
        "spad":{i:(160+i*16,60+i*2) for i in range(12)},
        "dc":{"logic":((42400,41100),(42500,41200)),
              "readout":((42900,41100),(43000,41200))},
        "load":(1234,60000000,61000000,480),
        "doppler":(62000000,63000000,640),
        "sideband":(64000000,65000000,63000000,640),
        "prepare":(62000000,63000000,400)
    }

def _range(value,lo,hi):
    if type(value) is not int or not lo<=value<=hi:
        raise ValueError("calibration range")
    return value

def _row(row,spec):
    if len(row)!=len(spec):
        raise ValueError("calibration shape")
    for x,(lo,hi) in zip(row,spec):
        _range(x,lo,hi)
    return row

def validate_calibration(c):
    if c["version"]!=PROFILE_VERSION or c["status"]!="SYNTHETIC_ONLY" or c["clock_hz"]!=125000000:
        raise ValueError("only versioned synthetic profiles accepted")
    _range(c["gap"],16384,100000)
    f=(1,125000000); a=(0,65535); t=(80,10000)
    for k,row in c["single"].items():
        _range(k,0,11); _row(row,(f,f,a,t,a))
    for k,row in c["pair"].items():
        if len(k)!=2 or k[0]>=k[1]: raise ValueError("ordered pair required")
        _range(k[0],0,11); _range(k[1],0,11)
        _row(row,(f,f,f,f,a,t,a,a))
    for k,row in c["spad"].items():
        _range(k,0,11); _row(row,(t,(1,10000)))
        if row[1]>row[0]: raise ValueError("threshold above window")
    for zone,frames in c["dc"].items():
        if zone not in ("logic","readout") or len(frames)!=2: raise ValueError("DC zone")
        for frame in frames: _row(frame,(a,a))
    _row(c["load"],(a,f,f,t)); _row(c["doppler"],(f,f,t))
    _row(c["sideband"],(f,f,f,t)); _row(c["prepare"],(f,f,t))
    return c
