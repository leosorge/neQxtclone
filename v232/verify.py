"""Validate observed RTL trace for trusted fixtures, package observed results for any input."""
import argparse, json, re
from pathlib import Path
def rows(p):
    return [line.split("\t") for line in p.read_text().splitlines() if line]
def parse(folder):
    summary=dict(rows(folder/"summary.tsv"))
    for k in summary.keys()-{"status","mailbox"}:summary[k]=int(summary[k])
    profiles=[]
    for board,ch,raw in rows(folder/"profiles.tsv"):
        d=int(raw,16)
        profiles.append(dict(board=int(board),channel=int(ch),word_hex=f"0x{d:016x}",ftw=d&0xffffffff,phase=(d>>32)&65535,asf=(d>>48)&16383))
    pulses=[dict(mask=int(m),start_tick=int(t),duration_ticks=int(w)) for m,t,w in rows(folder/"pulses.tsv")]
    mail=[dict(code="0x"+m,cycle=int(c),events=int(e)) for m,c,e in rows(folder/"mail.tsv")]
    uart=(folder/"uart.txt").read_text(errors="replace")
    matches=re.findall(r"^NQ32_COUNTS (\d+) (\d+)$",uart,re.M)
    return dict(schema="neqxt.v232.observed.v1",input=json.loads((folder/"input.json").read_text()),summary=summary,profiles=profiles,pulses=pulses,mail=mail,uart=uart,counts=list(map(int,matches[-1])) if matches else None)
def expected_trace(plan):
    profiles=[];pulses=[];events=8;counts=[0,0] # four DDS init + four base events
    def profile(ch,hz,phase,amp):
        ftw=hz*(1<<32)//1000000000
        profiles.append((1,ch,ftw,phase,amp>>2))
    for k,q,t,pa,pb in plan:
        if k==1:
            ch=2*q;hz=70000000+20000*q;amp=1000+10*q
            profile(ch,hz,0,amp);profile(ch+1,hz+1000,pa,amp)
            pulses.append((3<<ch,t));events+=6
        elif k==2:
            for ch,hz,ph in [(0,69999000,pa),(1,70001000,pa),(2,70019000,pb),(3,70021000,pb)]:
                profile(ch,hz,ph,1128)
            pulses.append((15,t));events+=10
        else:
            profile(2*q,62000000,0,1000);profile(2*q+1,63000000,0,1000)
            pulses.append((3<<(2*q),t+32));events+=7;counts[q]=8
    return profiles,pulses,events,counts
def validate(folder,r,fixture):
    s=r["summary"]
    if fixture=="loop":
        assert s["status"]=="TIMEOUT" and s["events"]==4 and not r["pulses"] and not r["profiles"]
        assert any(m["code"]=="0x23200100" for m in r["mail"]),r
        return
    if fixture in ("unmapped","syntax_error"):
        assert s["status"]=="REJECT" and s["events"]==4 and not r["pulses"] and not r["profiles"] and s["interlock_latched"]==1,r
        assert ("ValueError" if fixture=="unmapped" else "SyntaxError") in r["uart"],r
        return
    if fixture=="custom": # no host execution of untrusted Python
        assert s["status"] in ("PASS","REJECT","TIMEOUT"),s
        return
    ns={}
    for p in ("v215/quantum.py","v219/qasm3.py","v228/compiler.py"):
        exec(Path(p).read_text(),ns)
    # Only the checked-in fixtures are evaluated on the host for reference.
    exec(Path("v232/examples",fixture+".py").read_text(),ns)
    plan=ns["compile_plan"](ns["q"])
    profiles,pulses,events,counts=expected_trace(plan)
    actual=[(x["board"],x["channel"],x["ftw"],x["phase"],x["asf"]) for x in r["profiles"]]
    assert actual==profiles,(actual,profiles)
    assert [(x["mask"],x["duration_ticks"]) for x in r["pulses"]]==pulses,r
    assert s["status"]=="PASS" and s["events"]==events and s["verified"]==16 and s["interlock_latched"]==1,s
    assert s["profiles"]==len(profiles) and s["pulses"]==len(pulses) and s["uart_error"]==0,s
    assert r["counts"]==counts,(r["counts"],counts,r["uart"])
    assert fixture.upper()+"_USER" in r["uart"],r["uart"]
    assert s["dc_rows"]==16 and s["ldac"]==1
    assert all(b["start_tick"]>=a["start_tick"]+a["duration_ticks"] for a,b in zip(r["pulses"],r["pulses"][1:]))
    if fixture=="bell":
        assert s["events"]==74 and len(profiles)==22 and len(pulses)==10
        # Original V2.28 reference widths and masks are an independent baseline.
        assert pulses==[(3,160),(12,168),(3,160),(12,168),(15,960),(3,160),(12,168),(12,168),(3,160),(12,160)]
def main():
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("fixture",choices=["bell","xx","rotations","qasm","unmapped","syntax_error","loop","custom"]);a=p.parse_args()
    r=parse(a.folder);validate(a.folder,r,a.fixture)
    r["test"]=a.fixture;r["verified_against_fixture"]=a.fixture!="custom"
    (a.folder/"observed.json").write_text(json.dumps(r,indent=2))
    print("PASS validation",a.fixture,r["summary"],flush=True)
if __name__=="__main__":main()
