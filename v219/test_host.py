import gc
ns={}
for f in ('v215/quantum.py','v217/calibration.py','v217/backend.py','v217/fixture.py','v219/qasm3.py'):
    exec(open(f).read(),ns)
def result(n): assert n==219
ns['result']=result
exec(open('v219/test_target.py').read(),ns)
# Independent ideal amplitude verifier from V2.15, including every basis
# column of CNOT and CCX, then check QASM mapping matches those primitives.
import runpy
ref=runpy.run_path('v215/test_host.py')
compile_qasm=ns['compile_qasm']
hdr='OPENQASM 3.0; include "stdgates.inc"; '
for text, build,n in [('cx q[0],q[1];',lambda q:q.cnot(0,1),2),('ccx q[0],q[1],q[2];',lambda q:q.toffoli(0,1,2),3)]:
    p=compile_qasm(hdr+'qubit['+str(n)+'] q; '+text)
    q=ns['QuantumProgram'](n);build(q)
    assert p.program.native()==q.native()
p=compile_qasm(hdr+'qubit[12] q; h q[0];'+''.join('cx q[0],q['+str(i)+'];' for i in range(1,12)))
out=ref['native'](p.program.native(),12,ref['basis'](12,0))
assert abs(abs(out[0])**2-.5)<1e-10 and abs(abs(out[-1])**2-.5)<1e-10
assert sum(abs(x)**2 for x in out[1:-1])<1e-10
# Capacity and bounded source checks
for s in ('x q;'*193, ' '*4096, 'rx(9*pi) q;'):
    try: compile_qasm(hdr+'qubit q; '+s)
    except ValueError: pass
    else: raise AssertionError('limit accepted')
print('PASS QASM219 host: Bell, GHZ12, CCX, mapping, angle quantization and rejection')
