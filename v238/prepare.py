"""Generate optimized firmware/monitor; preserve RTL exactly from V2.35."""
from pathlib import Path
import runpy
runpy.run_path("v235/prepare.py")
b=Path("build/v238");b.mkdir(parents=True,exist_ok=True)
def gen(name,mods=()):
 s=Path("build/v235",name).read_text()
 for a,z in mods:
  assert s.count(a)==1,(name,a,s.count(a));s=s.replace(a,z)
 (b/name).write_text(s)
gen("service.c",[
 ("case NQ_SEQUENCE:o.rc=nq_sequence(&d,r.plan,r.a,o.counts);break;",
  """case NQ_SEQUENCE:
      /* Sole worker, bounded polling only during the coherent sequence.
       * IRQs remain enabled. Legacy tasks retain normal tick-based wait. */
      d.yield=NULL;d.polls=1000000;
      o.rc=nq_sequence(&d,r.plan,r.a,o.counts);
      d.yield=taskwait;d.polls=1000;break;""")])
gen("driver.c",[
 ("ts+=LEAD;","ts+=d->yield?LEAD:2048u;"),
 ("epoch+=32768;","epoch+=d->yield?32768u:8192u;"),
 ("int nq_dds_profile(nq_driver *d,unsigned ch,uint32_t hz,uint16_t phase,uint16_t amp){","static int stage_profile(nq_driver *d,unsigned ch,uint32_t hz,uint16_t phase,uint16_t amp){"),
 ("""    TRY(waitreg(d,PROFILE,1u<<ch,1u<<ch));
    TRY(event(d,0x9014,ch==12?0:1+ch/4));
    TRY(waitreg(d,PROFILE,1u<<ch,0));
    return waitreg(d,PROFILE,1u<<(16+ch),1u<<(16+ch));
}""",
 """    return waitreg(d,PROFILE,1u<<ch,1u<<ch);
}
/* All selected channels must be staged, then one IO_UPDATE per board.
 * No pending data outside this gate's requested mask may be committed. */
static int commit_profiles(nq_driver *d,unsigned mask){
    if((R(PROFILE)&0x1fffu)!=mask)return fault(d,NQ_FAULT);
    for(unsigned b=0;b<4;b++){
        unsigned group=(b==0?0x1000u:15u<<(4*(b-1)))&mask;
        if(!group)continue;
        TRY(waitreg(d,STATUS,(1u<<2)|(1u<<9),0));
        TRY(event(d,0x9014,b));
        TRY(waitreg(d,PROFILE,group,0));
        TRY(waitreg(d,PROFILE,group<<16,group<<16));
    }
    return waitreg(d,STATUS,(1u<<2)|(1u<<9),0);
}
int nq_dds_profile(nq_driver *d,unsigned ch,uint32_t hz,uint16_t phase,uint16_t amp){
    TRY(stage_profile(d,ch,hz,phase,amp));
    return commit_profiles(d,1u<<ch);
}"""),
 ("        TRY(nq_dds_profile(d,ch,hz,0,amp));\n        TRY(nq_dds_profile(d,ch+1,hz+1000,s.pa,amp));",
  "        TRY(stage_profile(d,ch,hz,0,amp));\n        TRY(stage_profile(d,ch+1,hz+1000,s.pa,amp));\n        TRY(commit_profiles(d,3u<<ch));"),
 ("""        TRY(nq_dds_profile(d,ca,ha-1000,s.pa,1128));
        TRY(nq_dds_profile(d,ca+1,ha+1000,s.pa,1128));
        TRY(nq_dds_profile(d,cb,hb-1000,s.pb,1128));
        TRY(nq_dds_profile(d,cb+1,hb+1000,s.pb,1128));""",
 """        TRY(stage_profile(d,ca,ha-1000,s.pa,1128));
        TRY(stage_profile(d,ca+1,ha+1000,s.pa,1128));
        TRY(stage_profile(d,cb,hb-1000,s.pb,1128));
        TRY(stage_profile(d,cb+1,hb+1000,s.pb,1128));
        TRY(commit_profiles(d,(3u<<ca)|(3u<<cb)));"""),
 ("        TRY(nq_dds_profile(d,ch,62000000,0,1000));\n        TRY(nq_dds_profile(d,ch+1,63000000,0,1000));",
  "        TRY(stage_profile(d,ch,62000000,0,1000));\n        TRY(stage_profile(d,ch+1,63000000,0,1000));\n        TRY(commit_profiles(d,3u<<ch));")])
gen("sim.cpp",[
 ('std::ofstream profile_log{"profiles.tsv"};',
  'std::ofstream profile_log{"profiles.tsv"},update_log{"updates.tsv"};\n unsigned staged[4]={},fresh[4]={};'),
 ("     profiles++;","     profiles++;staged[board]|=1u<<ch;"),
 ("  if(up&~prev_update)updates++;",
 """  if(up&~prev_update)updates++;
  for(unsigned b=0;b<4;b++)if(((up&~prev_update)>>b&1)&&staged[b]){
   check(!t.laser_candidate,"IO_UPDATE during pulse");
   update_log<<b<<"\\t"<<staged[b]<<"\\t"<<t.rtio_now<<"\\n";
   fresh[b]|=staged[b];staged[b]=0;
  }"""),
 ('if(mask){if(prev_mask){report("FAIL_MASK",n);return 1;}on=top.rtio_now;prev_ions=ions;}',
  '''if(mask){if(prev_mask){report("FAIL_MASK",n);return 1;}
    for(unsigned b=1;b<=3;b++){spi.check(spi.staged[b]==0&&spi.fresh[b]==((mask>>(4*(b-1)))&15),"pulse without fresh grouped update");spi.fresh[b]=0;}
    on=top.rtio_now;prev_ions=ions;}''')])
for name in ("sequence.h","service.h","main.c","python_task.c","compiler.py","dispatch.sv","neqxt_soc_v225b.sv"):gen(name)
