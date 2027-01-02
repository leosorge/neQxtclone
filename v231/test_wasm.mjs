import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const {loadMicroPython}=await import(pathToFileURL(resolve(process.argv[2]||'build/v231','micropython.mjs')));
const mp=await loadMicroPython({heapsize:4*1024*1024});
for(const p of ['v215/quantum.py','v219/qasm3.py','v228/compiler.py','v231/lab_backend.py'])mp.runPython(readFileSync(p,'utf8'));
function run(code){mp.runPython(code+'\n__out=json.dumps(lab_report(q,1024,7))');return JSON.parse(mp.globals.get('__out'));}
function near(a,b){assert.ok(Math.abs(a-b)<1e-8,[a,b]);}
let r=run('q=QuantumProgram(2)\nq.h(0)\nq.cnot(0,1)\nq.measure(0)\nq.measure(1)');
near(r.states[0][4],.5);near(r.states[3][4],.5);near(r.entanglement.concurrence,1);assert.equal(r.trace.events,70);assert.equal(r.trace.profile_count,22);
r=run('q=QuantumProgram(12)\nq.h(0)\nfor i in range(1,12): q.cnot(0,i)');
assert.equal(r.states.length,4096);near(r.states[0][4],.5);near(r.states[4095][4],.5);assert.equal(r.trace.available,false);
r=run('q=QuantumProgram(3)\nq.x(0)\nq.x(1)\nq.toffoli(0,1,2)');
near(r.states[7][4],1);
console.log('PASS actual MicroPython WASM: Bell, GHZ12, Toffoli, synthetic RTIO trace');
