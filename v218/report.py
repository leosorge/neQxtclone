"""Generate JSON, CSV and standalone interactive viewer from calculated data."""
import csv,json,sys
from pathlib import Path
from dataclasses import asdict
import numpy as np
from twin import Twin
def serial(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x))
def main():
    out=Path(sys.argv[1] if len(sys.argv)>1 else "build/v218")
    out.mkdir(parents=True,exist_ok=True)
    t=Twin();dc=t.dc_profile(0);x,err=t.equilibrium(0,dc);m=t.modes(x,dc)
    stability=[]
    for pos in np.linspace(0,t.p.distance_um,21):
        v=t.dc_profile(pos);xx,e=t.equilibrium(pos,v,x+pos*1e-6/t.ell)
        stability.append(float(np.linalg.eigvalsh(t.hessian(xx,v)).min()))
    runs=[t.shuttling(u) for u in (10,25,50,100)]
    result=dict(status="HYPOTHETICAL_REDUCED_MODEL",parameters=asdict(t.p),
                ell_um=t.ell*1e6,rf_peak_V=t.rf_peak,rf_radial_MHz=t.wrf/(2*np.pi*1e6),
                position_um=x*t.ell*1e6,equilibrium_residual=err,
                chain_um=np.ptp(x)*t.ell*1e6,min_spacing_um=np.min(np.diff(x))*t.ell*1e6,
                min_stability_eigenvalue=min(stability),
                electrode_x_um=t.centers[:,0]*t.ell*1e6,
                equilibrium_dc_V=dc,
                modes={k:dict(frequencies_MHz=f,vectors=Q.T) for k,(f,Q,_) in m.items()},
                runs=runs)
    raw=json.dumps(result,default=serial,allow_nan=False,separators=(",",":"))
    (out/"results.json").write_text(raw)
    with (out/"modes.csv").open("w") as f:
        w=csv.writer(f);w.writerow(["axis","mode","MHz"]+[f"ion_{i}" for i in range(12)])
        for k,(freq,Q,_) in m.items():
            for j in range(12):w.writerow([k,j+1,freq[j],*Q[:,j]])
    with (out/"dc_transport.csv").open("w") as f:
        w=csv.writer(f);w.writerow(["duration_us","time_us","target_um"]+[f"DC_proxy_{i:02d}_V" for i in range(38)])
        for r in runs:
            for i,tt in enumerate(r["time_us"]):w.writerow([r["duration_us"],tt,r["target_um"][i],*r["voltages"][i]])
    with (out/"shuttling.csv").open("w") as f:
        w=csv.writer(f);w.writerow(["duration_us","time_us","target_um","COM_um"]+[f"ion_{i}_um" for i in range(12)])
        for r in runs:
            for i,tt in enumerate(r["time_us"]):w.writerow([r["duration_us"],tt,r["target_um"][i],r["com_um"][i],*r["positions_um"][i]])
    template=Path(__file__).with_name("viewer_template.html").read_text()
    (out/"neQxt_V2.18_Gemello.html").write_text(template.replace("/*DATA*/null",raw))
    print("V2.18: chain %.6f um, min spacing %.6f um, RF amplitude model %.4f V, %d modes"%(result["chain_um"],result["min_spacing_um"],t.rf_peak,36))
    for k,(f,_,_) in m.items():print(k,"mode MHz",round(f[0],6),round(f[-1],6))
    for r in runs:print(r["duration_us"],"us residual_COM_nm",r["residual_com_nm"],"equivalent_quanta",sum(r["equivalent_quanta"]))
    print("PASS generated JSON, CSV, HTML in",out)
if __name__=="__main__":main()
