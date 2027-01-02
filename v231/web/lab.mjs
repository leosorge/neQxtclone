const $=id=>document.getElementById(id);
const examples={
bell:`# Stato di Bell: (|00> + |11>)/sqrt(2)
q = QuantumProgram(2)
q.h(0)
q.cnot(0, 1)
q.measure(0)
q.measure(1)
print("Bell: ", q.summary())
`,
xx:`# Interazione XX, angolo pi/2
q = QuantumProgram(2)
q.xx(0, 1, 2048)
q.measure(0)
q.measure(1)
print(q.native())
`,
ghz:`# GHZ a 12 qubit: modello matematico
q = QuantumProgram(12)
q.h(0)
for i in range(1, 12):
    q.cnot(0, i)
for i in range(12):
    q.measure(i)
print("GHZ12:", q.summary())
`,
toffoli:`# Toffoli: |011> -> |111>
q = QuantumProgram(3)
q.x(0)
q.x(1)
q.toffoli(0, 1, 2)
for i in range(3):
    q.measure(i)
print("CCX:", q.summary())
`,
qasm:`# OpenQASM 3 con parser MicroPython
source = """OPENQASM 3.0;
include "stdgates.inc";
qubit[2] q;
bit[2] c;
h q[0];
cx q[0], q[1];
c = measure q;
"""
q = compile_qasm(source).program
print(q.summary())
`,
single:`# Rotazioni: angoli in pi/4096
q = QuantumProgram(1)
q.ry(0, 2048)
q.rz(0, 2048)
q.measure(0)
print(q.native())
`};
let result=null,worker=null,timeout=null,page=0,selected=0,busy=false;
const fmt=(x,n=4)=>Math.abs(Number(x))<1e-12?'0':Number(x).toFixed(n);
const pct=x=>(100*Number(x)).toFixed(2)+'%';
const int=x=>Number(x).toLocaleString('it-IT');
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
const setStatus=(s,c='')=>{$('status').textContent=s;$('status').className=c;};
function lines(){let c=$('code');$('lines').textContent=Array.from({length:c.value.split('\n').length},(_,i)=>i+1).join('\n');$('lines').scrollTop=c.scrollTop;}
function download(name,data,type){const u=URL.createObjectURL(new Blob([data],{type}));let a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function choose(){if(busy)return;$('code').value=examples[$('example').value];lines();}
$('example').addEventListener('change',choose);$('code').addEventListener('input',lines);$('code').addEventListener('scroll',lines);
$('code').addEventListener('keydown',e=>{if(e.key==='Tab'){e.preventDefault();let c=$('code');let a=c.selectionStart,b=c.selectionEnd;c.setRangeText('    ',a,b,'end');lines();}if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();run();}});
$('saveCode').addEventListener('click',()=>download('neQxt_program.py',$('code').value,'text/x-python'));
$('clearConsole').addEventListener('click',()=>{$('console').textContent='';});
$('exportJson').addEventListener('click',()=>result&&download('neQxt_V231_risultati.json',JSON.stringify(result,null,2),'application/json'));
$('exportCsv').addEventListener('click',()=>{if(result)download('neQxt_V231_stato.csv','index,basis,real,imag,probability\n'+result.states.map(s=>s.join(',')).join('\n'),'text/csv');});
function finish(){if(timeout)clearTimeout(timeout);timeout=null;if(worker)worker.terminate();worker=null;busy=false;$('run').disabled=false;$('stop').disabled=true;$('example').disabled=false;}
function run(){
 if(busy)return;
 const code=$('code').value,shots=Number($('shots').value),seed=Number($('seed').value);
 if(!$('shots').value.trim()||!$('seed').value.trim()||!code.trim()||code.length>50000||!Number.isInteger(shots)||shots<0||shots>10000||!Number.isInteger(seed)||seed<0||seed>4294967295){setStatus('Codice o parametri fuori intervallo.','error');return;}
 busy=true;$('run').disabled=true;$('stop').disabled=false;$('example').disabled=true;$('console').textContent='';setStatus('Avvio interprete…');
 $('resultStatus').textContent=result?'Risultati precedenti · nuova esecuzione in corso':'Esecuzione in corso…';
 worker=new Worker(new URL('./worker.mjs',import.meta.url),{type:'module'});
 worker.onmessage=({data:m})=>{
  if(m.type==='log'){$('console').textContent+=m.text+'\n';$('console').scrollTop=$('console').scrollHeight;}
  else if(m.type==='runtime'){$('runtimeDot').classList.add('ready');$('runtimeDetail').textContent='MicroPython '+m.version+' · '+m.platform;}
  else if(m.type==='status')setStatus(m.text);
  else if(m.type==='error'){$('console').textContent+='\n'+m.text+'\n';setStatus('Errore di esecuzione. Vedi console.','error');$('resultStatus').textContent=result?'Ultimi risultati validi · nuova esecuzione fallita':'Nessun risultato valido';finish();}
  else if(m.type==='result'){result=m.result;page=0;selected=0;try{render();setStatus('Esecuzione completata.','ok');}catch(e){setStatus('Errore nel rendering: '+e.message,'error');}finish();}
 };
 worker.onerror=e=>{setStatus('Errore di avvio MicroPython: '+e.message,'error');$('resultStatus').textContent=result?'Ultimi risultati validi · nuova esecuzione fallita':'Nessun risultato valido';finish();};
 timeout=setTimeout(()=>{setStatus('Tempo massimo (30 s) superato. Interprete terminato.','error');$('resultStatus').textContent=result?'Ultimi risultati validi · timeout':'Nessun risultato valido';finish();},30000);
 worker.postMessage({code,shots,seed});
}
$('run').addEventListener('click',run);$('stop').addEventListener('click',()=>{if(busy){finish();setStatus('Interrotto.','error');$('resultStatus').textContent=result?'Ultimi risultati validi · interrotto':'Nessun risultato valido';}});
document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('[data-tab]').forEach(x=>x.setAttribute('aria-selected',String(x===b)));document.querySelectorAll('.tab').forEach(t=>t.hidden=t.id!=='tab-'+b.dataset.tab);}));
function render(){
 $('exportJson').disabled=false;$('exportCsv').disabled=false;
 $('resultStatus').textContent='Ultima esecuzione · '+int(result.shots)+' shot · seed '+result.seed;
 const values=[result.n,result.native.length,result.trace.available?result.trace.events:'—',fmt(result.norm,6)];
 [...$('metrics').querySelectorAll('strong')].forEach((e,i)=>e.textContent=values[i]);
 renderStates();renderIons();renderTrace();renderNative();
}
$('nonzero').addEventListener('change',()=>{page=0;renderStates();});$('prev').addEventListener('click',()=>{page--;renderStates();});$('next').addEventListener('click',()=>{page++;renderStates();});
function renderStates(){
 if(!result)return;
 const e=result.entanglement;
 $('ent').hidden=!e;
 if(e)$('ent').innerHTML='<div><span>Concurrence</span><strong>'+fmt(e.concurrence,4)+'</strong></div><div><span>Fedeltà ideale Φ⁺</span><strong>'+pct(e.bell_fidelity)+'</strong></div><div><span>Parità XX / ZZ</span><strong>'+fmt(e.xx,3)+' / '+fmt(e.zz,3)+'</strong></div><div class="note">Indicatori dello stato puro matematico; non misure sperimentali.</div>';
 $('basisOrder').textContent=(result.explicit_measure?'Misura terminale: ':'Misura virtuale di tutti i qubit: ')+result.measured.slice().reverse().map(x=>'q'+x).join(' · ')+' (da sinistra a destra).';
 const probs=result.measurement.filter(x=>x[1]>1e-12||x[2]>0).sort((a,b)=>b[1]-a[1]);
 $('probPlot').className='';
 $('probPlot').innerHTML=probs.slice(0,10).map(([label,p,n])=>'<div class="prob-row"><span>|'+esc(label)+'⟩</span><div class="prob-track"><div class="prob-fill" style="width:'+Math.min(100,Math.max(0,p*100))+'%"></div></div><span class="num">'+pct(p)+'</span><span class="num">'+int(n)+'</span></div>').join('')+(probs.length>10?'<p class="sub">Mostrati i 10 esiti più probabili; JSON contiene tutti gli esiti.</p>':'')+'<p class="sub">Probabilità esatta del modello · conteggio di shot pseudo-casuali.</p>';
 let rows=$('nonzero').checked?result.states.filter(x=>x[4]>1e-12):result.states;
 const size=48,max=Math.max(0,Math.ceil(rows.length/size)-1);page=Math.max(0,Math.min(max,page));
 $('pageInfo').textContent=rows.length+' stati · '+(page+1)+'/'+(max+1);
 $('prev').disabled=page===0;$('next').disabled=page===max;
 $('stateRows').innerHTML=rows.slice(page*size,(page+1)*size).map(s=>'<tr><td>|'+esc(s[1])+'⟩</td><td>'+fmt(s[2],6)+'</td><td>'+fmt(s[3],6)+'</td><td>'+pct(s[4])+'</td></tr>').join('');
}
function renderIons(){
 $('ionChain').innerHTML=result.marginals.map(m=>'<div class="ion"><div class="ion-disc" style="background:linear-gradient(to top,#78d6b4 '+Math.max(0,Math.min(100,m.p1*100))+'%,#243846 0)"></div><small>q'+int(m.ion)+'</small><small>'+pct(m.p1)+'</small></div>').join('');
 $('ionRows').innerHTML=result.marginals.map(m=>'<tr><td>q'+int(m.ion)+'</td><td>'+pct(m.p1)+'</td><td>'+fmt(m.x)+'</td><td>'+fmt(m.y)+'</td><td>'+fmt(m.z)+'</td><td>'+fmt(m.purity)+'</td></tr>').join('');
}
function renderTrace(){
 let t=result.trace;
 $('traceStatus').textContent=t.available?'Previsione V2.28 · impulsi locali con durate esatte; intervalli fra blocchi non determinati.':'Traccia non disponibile: '+t.reason+'. Il modello quantistico è comunque eseguito.';
 $('traceCounts').innerHTML=t.available?'<span>Init: '+int(t.init_events)+'</span><span>Profili DDS: '+int(t.profile_count)+'</span><span>Impulsi: '+int(t.pulse_count)+'</span><span>Eventi RTIO: '+int(t.events)+'</span>':'';
 $('timeline').innerHTML='';$('selectedBlock').innerHTML='';
 if(!t.available)return;
 let max=Math.max(...t.blocks.map(b=>b.ticks));
 for(let [i,b] of t.blocks.entries()){
  let btn=document.createElement('button');btn.className='pulse'+(i===selected?' selected':'');btn.setAttribute('aria-pressed',String(i===selected));
  btn.innerHTML='<small>#'+int(b.index)+'</small><strong>'+esc(b.label)+(b.kind===2?' q0–1':' q'+int(b.ion))+'</strong><div class="pulsebar" style="width:'+Math.max(5,100*b.ticks/max)+'%"></div><small>'+fmt(b.ticks*0.008,3)+' µs</small>';
  btn.onclick=()=>{selected=i;document.querySelectorAll('.pulse').forEach((el,j)=>{el.classList.toggle('selected',j===i);el.setAttribute('aria-pressed',String(j===i));});showBlock();};$('timeline').append(btn);
 }
 showBlock();
}
function showBlock(){
 const b=result.trace.blocks[selected];
 const table=(headers,rows)=>'<div class="table-scroll"><table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 $('selectedBlock').innerHTML='<h4>Blocco '+b.index+' — '+esc(b.label)+' · maschera 0x'+Number(b.mask).toString(16).toUpperCase()+'</h4><p class="sub">Urukul laser 1 · profili caricati prima dell’impulso. Fase in unità 2π/65536, ampiezza: codice sintetico.</p>'+table(['DDS','MHz','Fase °','Amp','FTW hex','MMIO low/high'],b.profiles.map(p=>[p.channel,fmt(p.hz/1e6,6),fmt(p.phase*360/65536,2),p.amp,'0x'+Number(p.ftw).toString(16).padStart(8,'0').toUpperCase(),p.stage_low+' / '+p.stage_high]))+'<p class="sub">Per ciascun profilo: evento 0x9010 (trasferimento), 0x9014 (IO_UPDATE).</p><h4>Eventi temporizzati del blocco</h4>'+table(['Tick','µs','Destinazione','Dato','Evento'],b.edges.map(e=>[e.offset,fmt(e.offset*.008,3),e.code,'0x'+Number(e.data).toString(16).toUpperCase(),e.label]));
}
function renderNative(){
 $('nativeRows').innerHTML=result.native.map((op,i)=>{
  let ion=op[0]==='XX'?op[1]+', '+op[2]:op[1],a=op[0]==='MEASURE'?'—':op[op.length-1];
  return '<tr><td>'+int(i+1)+'</td><td>'+esc(op[0])+'</td><td>'+esc(ion)+'</td><td>'+esc(a)+'</td></tr>';
 }).join('');
}
choose();
// First run demonstrates a functioning reference circuit without user effort.
run();
