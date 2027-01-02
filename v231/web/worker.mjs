import {loadMicroPython} from './runtime/micropython.mjs';
let chars=0;
function log(line){if(chars<16000){const s=String(line).slice(0,16000-chars);chars+=s.length;postMessage({type:'log',text:s});}}
const files=['quantum.py','qasm3.py','compiler.py','lab_backend.py'];
self.onmessage=async({data})=>{
 try{
  postMessage({type:'status',text:'Caricamento MicroPython WASM…'});
  const mp=await loadMicroPython({heapsize:4*1024*1024,stdout:log,stderr:log});
  const sources=await Promise.all(files.map(async name=>{
   const r=await fetch(new URL('python/'+name,import.meta.url));
   if(!r.ok)throw Error('Sorgente non disponibile: '+name);
   return r.text();
  }));
  for (const source of sources)mp.runPython(source);
  mp.runPython('import sys\n__lab_version=str(sys.implementation.version)\n__lab_platform=sys.platform');
  postMessage({type:'runtime',version:mp.globals.get('__lab_version'),platform:mp.globals.get('__lab_platform')});
  postMessage({type:'status',text:'Esecuzione programma…'});
  mp.runPython(data.code);
  postMessage({type:'status',text:'Calcolo stati e traccia RTIO…'});
  mp.runPython('import json as __lab_json\n__lab_output=__lab_json.dumps(lab_report(q,'+Number(data.shots)+','+Number(data.seed)+'))');
  const result=JSON.parse(mp.globals.get('__lab_output'));
  postMessage({type:'result',result});
 }catch(e){postMessage({type:'error',text:String(e?.message||e)});}
};
