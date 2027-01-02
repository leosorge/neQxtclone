"""Generate V2.35 from V2.33; preserve old versions."""
from pathlib import Path
import runpy,json
runpy.run_path("v233/prepare.py")
b=Path("build/v235");b.mkdir(parents=True,exist_ok=True)
def gen(name,mods=()):
    s=Path("build/v233",name).read_text()
    for a,z in mods:
        assert s.count(a)==1,(name,a,s.count(a))
        s=s.replace(a,z)
    (b/name).write_text(s)
gen("dispatch.sv",[
 ("wire issue=event_stb&&!reject;","wire valid_ion_select;\n ion_select235 sel235(.ions(ed[11:0]),.valid(valid_ion_select));\n wire issue=event_stb&&!reject;"),
 ("ed==0||ed>4095||\n   ((ed!=3)&&((ed&(ed-1))!=0));","ed>4095||!valid_ion_select;")])
gen("compiler.py",[
 ("Synthetic V2.33 compiler: 12 sequentially addressed ions; XX only q0/q1.","Synthetic V2.35 compiler: XX across distinct DDS pairs."),
 ('''                if (q,r) not in ((0,1),(1,0)):
                    raise ValueError("unmapped XX pair")
                if a:
                    pa=(-frames[0]+(32768 if a<0 else 0))&65535
                    pb=(128-frames[1])&65535
                    plan.append((2,0,max(80,abs(a)*960//2048),pa,pb))''',
 '''                if q>r:
                    q,r=r,q
                if q==r or q%6==r%6:
                    raise ValueError("XX pair shares DDS channels")
                if a:
                    pa=(128*q-frames[q]+(32768 if a<0 else 0))&65535
                    pb=(128*r-frames[r])&65535
                    plan.append((2,(q<<4)|r,max(80,abs(a)*960//2048),pa,pb))''')])
gen("driver.c",[
 ("if(s.ion>11||s.kind<1||s.kind>3||s.ticks<80||s.ticks>15360)return NQ_RANGE;",
  """if(s.kind<1||s.kind>3||s.ticks<80||s.ticks>15360)return NQ_RANGE;
      if(s.kind==2){
        unsigned a=s.ion>>4,b=s.ion&15;
        if(a>=12||b>=12||a>=b||a%6==b%6)return NQ_RANGE;
      }else if(s.ion>=12)return NQ_RANGE;"""),
 ("else if(measured||(s.kind==2&&s.ion)||(s.kind==1&&s.pb))","else if(measured||(s.kind==1&&s.pb))"),
 ("""        TRY(nq_dds_profile(d,0,69999000,s.pa,1128));
        TRY(nq_dds_profile(d,1,70001000,s.pa,1128));
        TRY(nq_dds_profile(d,2,70019000,s.pb,1128));
        TRY(nq_dds_profile(d,3,70021000,s.pb,1128));
        TRY(event(d,0x9040,3));
        TRY(pulse(d,15,s.ticks,-1,0));""",
 """        unsigned a=s.ion>>4,b=s.ion&15,ca=2*(a%6),cb=2*(b%6);
        uint32_t ha=70000000+20000*a,hb=70000000+20000*b;
        TRY(nq_dds_profile(d,ca,ha-1000,s.pa,1128));
        TRY(nq_dds_profile(d,ca+1,ha+1000,s.pa,1128));
        TRY(nq_dds_profile(d,cb,hb-1000,s.pb,1128));
        TRY(nq_dds_profile(d,cb+1,hb+1000,s.pb,1128));
        TRY(event(d,0x9040,(1u<<a)|(1u<<b)));
        TRY(pulse(d,(3u<<ca)|(3u<<cb),s.ticks,-1,0));""")])
gen("python_task.c",[("bounded(a[1],0,11)","bounded(a[1],0,187)")])
for name in ("sequence.h","service.h","service.c","main.c","sim.cpp","neqxt_soc_v225b.sv"):gen(name)
out=Path("build/firmware232/sequence_sources.h")
with out.open("w") as a:
    for name,p in [("quantum_src","v215/quantum.py"),("qasm_src","v219/qasm3.py"),("compiler_src",str(b/"compiler.py"))]:
        a.write("static const char "+name+"[]=\n")
        for line in Path(p).read_text().splitlines(keepends=True):a.write(json.dumps(line)+"\n")
        a.write(";\n")
