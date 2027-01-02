"""Generate V2.33 from the protected SoC without modifying the validated versions."""
from pathlib import Path
import runpy
b=Path("build/v233");b.mkdir(parents=True,exist_ok=True)
runpy.run_path("v2321/prepare.py")
def rep(s,a,z):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,z)
def gen(src,dst,mods):
    s=Path(src).read_text()
    for a,z in mods:s=rep(s,a,z)
    (b/dst).write_text(s)
# One-hot ion selection is distinct from the 12 DDS gate bits.
# q0/q6 etc. share a DDS pair but require a new explicit selector.
gen("v225/dispatch.sv","dispatch.sv",[
("output reg [31:0] spad_count,output reg spad_result","output reg [31:0] spad_count,output reg spad_result,\n output wire [11:0] ion_candidate,output wire [3:0] spad_select,output wire spad_active"),
("wire issue=event_stb&&!reject;","""reg [11:0] selected_ions;
 wire [5:0] pair_mask=selected_ions[5:0]|selected_ions[11:6];
 wire [11:0] required_mask;
 genvar g;generate for(g=0;g<6;g=g+1)begin: pair_expand
   assign required_mask[2*g+:2]={2{pair_mask[g]}};
 end endgenerate
 assign ion_candidate=(laser_candidate!=0&&laser_candidate==required_mask)?selected_ions:12'b0;
 assign spad_select=ion;
 assign spad_active=window!=0;
 wire issue=event_stb&&!reject;"""),
("ed>4095||((ed[11:0]&~committed[11:0])!=0);","ed>4095||((ed[11:0]&~committed[11:0])!=0)||(ed!=0&&(selected_ions==0||ed[11:0]!=required_mask));"),
("32'h9028: reject=window!=0||ed[31:28]>11||ed[27:0]==0;","""32'h9028: reject=window!=0||ed[31:28]>11||ed[27:0]==0||
   (mask!=0&&selected_ions!=(12'b1<<ed[31:28]));
 32'h9040: reject=mask!=0||window!=0||ed==0||ed>4095||
   ((ed!=3)&&((ed&(ed-1))!=0));"""),
("spad_result<=0;sync_enable<=0;end","spad_result<=0;sync_enable<=0;selected_ions<=0;end"),
("window<=0;sync_enable<=0;end","window<=0;sync_enable<=0;selected_ions<=0;end"),
("if(issue&&ea==32'h9018) mask<=ed[11:0];","if(issue&&ea==32'h9040) selected_ions<=ed[11:0];\n if(issue&&ea==32'h9018) mask<=ed[11:0];")
])
gen("build/v2321/neqxt_soc_v225b.sv","neqxt_soc_v225b.sv",[
("output wire [127:0] samples,","output wire [127:0] samples,\n output wire [11:0] ion_candidate,output wire [3:0] spad_select,output wire spad_active,"),
(".faults,.spad_count,.spad_result);",".faults,.spad_count,.spad_result,.ion_candidate,.spad_select,.spad_active);")
])
gen("v228/compiler.py","compiler.py",[
("Synthetic fixture compiler V2.28: two addressed ions, four DDS tones.","Synthetic V2.33 compiler: 12 sequentially addressed ions; XX only q0/q1."),
("if q>1 or q in measured:","if q>11 or q in measured:"),
('if q>1:\n                    raise ValueError("unmapped single-ion fixture")','if q>11:\n                    raise ValueError("unmapped single-ion fixture")')
])
gen("v228/sequence.h","sequence.h",[("counts[2]","counts[12]")])
gen("v228/service.h","service.h",[("counts[2]","counts[12]")])
for p in ("service.c","main.c"):
    (b/p).write_bytes(Path("v228",p).read_bytes())
s=Path("v228/driver.c").read_text()
assert s.count("unsigned ch=2*s.ion;")==2
s=s.replace("unsigned ch=2*s.ion;","unsigned ch=2*(s.ion%6);")
for a,z in [
 ("counts[2])","counts[12])"),("s.ion>1||","s.ion>11||"),
 ("counts[0]=counts[1]=0;","for(unsigned q=0;q<12;q++)counts[q]=0;"),
 ("TRY(pulse(d,3u<<ch,s.ticks,-1,0));","TRY(event(d,0x9040,1u<<s.ion));\n        TRY(pulse(d,3u<<ch,s.ticks,-1,0));"),
 ("TRY(pulse(d,15,s.ticks,-1,0));","TRY(event(d,0x9040,3));\n        TRY(pulse(d,15,s.ticks,-1,0));"),
 ("TRY(pulse(d,3u<<ch,s.ticks,s.ion,&counts[s.ion]));","TRY(event(d,0x9040,1u<<s.ion));\n        TRY(pulse(d,3u<<ch,s.ticks,s.ion,&counts[s.ion]));")
]:s=rep(s,a,z)
(b/"driver.c").write_text(s)
gen("v232/python_task.c","python_task.c",[
 ("bounded(a[1],0,1)","bounded(a[1],0,11)"),
 ("mp_obj_t counts[2]={mp_obj_new_int_from_uint(o.counts[0]),mp_obj_new_int_from_uint(o.counts[1])};\n return mp_obj_new_tuple(2,counts);","mp_obj_t counts[12];for(unsigned q=0;q<12;q++)counts[q]=mp_obj_new_int_from_uint(o.counts[q]);\n return mp_obj_new_tuple(12,counts);"),
 ("print('NQ32_COUNTS', nq32_counts[0], nq32_counts[1])","print('NQ33_COUNTS', nq32_counts)")
])
gen("v232/main.cpp","sim.cpp",[
 ('check(board==1&&ch<4,"unexpected target");','check(board>=1&&board<=3&&ch<4,"unexpected target");'),
 ('std::ofstream pulses_out("pulses.tsv"),mail_out("mail.tsv"),summary("summary.tsv");','std::ofstream pulses_out("pulses.tsv"),ion_out("ion_pulses.tsv"),readout("readout.tsv"),mail_out("mail.tsv"),summary("summary.tsv");'),
 ('auto tick=[&](uint64_t n){top.clk=0;top.ttl_in=14|((n/8)&1);','''unsigned age=0;
 // Synthetic sequential camera/SPAD frontend: selected ROI q returns q+1
 // events at predetermined spacings within the 128-tick readout window.
 // No real SPAD array or optical calibration is claimed.
 auto tick=[&](uint64_t n){top.clk=0;
   unsigned hit=0;
   if(top.spad_active){if(top.spad_select>11)std::exit(1);hit=age>=4&&(age-4)/8<=top.spad_select&&(age-4)%8<3;age++;}
   else age=0;
   top.ttl_in=14|hit;'''),
 ('uint64_t on=0;','uint64_t on=0;unsigned prev_ions=0;'),
 ('unsigned mask=top.laser_candidate;','''unsigned mask=top.laser_candidate,ions=top.ion_candidate;
  if(top.spad_result)readout<<unsigned(top.spad_select)<<"\\t"<<top.spad_count<<"\\t"<<top.rtio_now<<"\\n";
  if((mask!=0)!=(ions!=0)||(prev_mask&&mask&&ions!=prev_ions)){report("FAIL_ION_ROUTE",n);return 1;}'''),
 ('on=top.rtio_now;}','on=top.rtio_now;prev_ions=ions;}'),
 ('pulses++;}','ion_out<<prev_ions<<"\\t"<<on<<"\\t"<<top.rtio_now-on<<"\\n";pulses++;prev_ions=0;}')
])
# Generate embedded libraries, unchanged quantum and OpenQASM API.
import json
out=Path("build/firmware232/sequence_sources.h");out.parent.mkdir(parents=True,exist_ok=True)
with out.open("w") as a:
    for name,p in [("quantum_src","v215/quantum.py"),("qasm_src","v219/qasm3.py"),("compiler_src",str(b/"compiler.py"))]:
        a.write("static const char "+name+"[]=\n")
        for line in Path(p).read_text().splitlines(keepends=True):a.write(json.dumps(line)+"\n")
        a.write(";\n")
