/* V2.32 browser bridge. No GitHub token, no local RTL execution. */
const $ = id=>document.getElementById(id);
const fmt = n=>Number(n).toLocaleString('it-IT');
const encoder=new TextEncoder();
let current=null,selectedSample='';
async function hash(source){
 const digest=await crypto.subtle.digest('SHA-256',encoder.encode(source));
 return [...new Uint8Array(digest)].map(x=>x.toString(16).padStart(2,'0')).join('');
}
function table(container,headers,rows){
 const t=document.createElement('table'),h=t.createTHead().insertRow();
 for(const x of headers){const c=document.createElement('th');c.textContent=x;h.append(c);}
 const b=t.createTBody();for(const vals of rows){const row=b.insertRow();for(const v of vals){const c=row.insertCell();c.textContent=String(v);}}
 container.replaceChildren(t);
}
function display(r){
 if(!['neqxt.v232.observed.v1','neqxt.v233.observed.v1'].includes(r.schema)||!r.input||!r.summary||!Array.isArray(r.profiles)||!Array.isArray(r.pulses)||r.profiles.length>300||r.pulses.length>64||typeof r.uart!=='string')throw new Error('Formato report non valido');
 const twelve=r.schema==='neqxt.v233.observed.v1';
 if(twelve&&(!Array.isArray(r.ion_pulses)||!Array.isArray(r.readouts)||r.ion_pulses.length!==r.pulses.length||r.readouts.length>65))throw Error('Report V2.33 non valido');
 current=r;
 const s=r.summary;
 $('ibexResult').hidden=false;
 $('ibexStatus').textContent=s.status+' · '+fmt(s.cycles)+' cicli · '+fmt(s.events)+' eventi RTIO totali · '+fmt(s.profiles)+' profili DDS · '+fmt(s.pulses)+' impulsi. SPAD sintetico: '+(r.counts? r.counts.join(' / '):'—');
 $('ibexUart').textContent=r.uart;
 $('ibexIonRoute').hidden=!twelve;
 if(twelve){
   const ions=m=>Array.from({length:12},(_,i)=>i).filter(i=>Number(m)&(1<<i)).map(i=>'q'+i).join(', ');
   table($('ibexIons'),['Ione','Maschera logica','Maschera DDS','Tick','Durata'],r.ion_pulses.map((p,i)=>[ions(p.ion_mask),'0x'+Number(p.ion_mask).toString(16),'0x'+Number(r.pulses[i].mask).toString(16),fmt(p.start_tick),fmt(p.duration_ticks)]));
   table($('ibexReadouts'),['Ione','Conteggio sintetico','Tick'],r.readouts.slice(1).map(p=>['q'+p.ion,p.count,fmt(p.tick)]));
 }
 const pr=r.protection;
 const expected=['0x23210001','0x23210002','0x23210011','0x23210012','0x23210013','0x23210014','0x2321600d'];
 const checked=pr?.version==='V2.32.3'&&pr.status==='PASS'&&pr.source_slot?.permissions==='R--'&&Array.isArray(pr.boot_probes)&&pr.boot_probes.map(x=>x.code).join(',')===expected.join(',');
 $('ibexProtection').textContent=checked?'Report V2.32.3: 7/7 prove PMP, slot sorgente R-- (report non firmato).':'Report precedente o dati PMP non presenti/non conformi.';
 table($('ibexPulses'),['Maschera','Inizio (tick)','Durata (tick)','Durata (µs)'],r.pulses.map(p=>['0x'+Number(p.mask).toString(16),fmt(p.start_tick),fmt(p.duration_ticks),(Number(p.duration_ticks)*.008).toFixed(3)]));
 table($('ibexProfiles'),['Scheda','Canale','FTW','Fase','ASF','Parola SPI'],r.profiles.map(p=>[p.board,p.channel,p.ftw,p.phase,p.asf,p.word_hex]));
 compare();
}
async function compare(){
 if(!current)return;
 try{
  const match=await hash($('code').value)===current.input.source_sha256;
  $('ibexMatch').textContent=match?'SHA-256 identico: report relativo al sorgente corrente.':'Sorgente diverso: questo report non è il risultato del programma corrente.';
 }catch(e){$('ibexMatch').textContent='Confronto SHA-256 non disponibile.';}
}
$('code').addEventListener('input',compare);
$('example').addEventListener('change',()=>setTimeout(compare,0));
$('ibexEncode').addEventListener('click',()=>{
 const bytes=encoder.encode($('code').value);
 if(!bytes.length||bytes.length>4096||bytes.includes(0)){$('ibexInputStatus').textContent='Sorgente non valido: 1–4096 byte UTF-8, senza NUL.';return;}
 $('ibexB64').value=btoa(String.fromCharCode(...bytes));$('ibexB64').select();$('ibexInputStatus').textContent=bytes.length+' byte. Copia il valore nel campo program_b64 del workflow.';
});
$('ibexCopy').addEventListener('click',async()=>{
 if(!$('ibexB64').value)return;
 try{await navigator.clipboard.writeText($('ibexB64').value);$('ibexInputStatus').textContent='Base64 copiato.';}catch(e){$('ibexB64').select();$('ibexInputStatus').textContent='Usa Ctrl+C per copiare il testo selezionato.';}
});
$('ibexFile').addEventListener('change',async e=>{
 const file=e.target.files[0];if(!file)return;
 try{if(file.size>2*1024*1024)throw Error('Report troppo grande');display(JSON.parse(await file.text()));}
 catch(e){$('ibexInputStatus').textContent='Errore: '+e.message;}finally{e.target.value='';}
});
$('ibexSample').addEventListener('change',async e=>{
 const name=e.target.value;selectedSample=name;$('ibexLoadSample').disabled=!name;if(!name)return;
 try{const response=await fetch('ibex/'+name+'.json');if(!response.ok)throw Error('Report non disponibile');display(await response.json());}
 catch(e){$('ibexInputStatus').textContent='Errore: '+e.message;}
});

$('ibexLoadSample').addEventListener('click',async()=>{
 if(!selectedSample)return;
 try{const r=await fetch('ibex/'+selectedSample+'.py');if(!r.ok)throw Error('Sorgente non disponibile');$('code').value=await r.text();$('code').dispatchEvent(new Event('input',{bubbles:true}));}
 catch(e){$('ibexInputStatus').textContent='Errore: '+e.message;}
});
