import gc
qasm=compile_qasm(bell_source)
plan=compile_plan(qasm.program)
assert plan==((1,0,160,49152,0),(1,1,168,49280,0),(1,0,160,16384,0),(1,1,168,16512,0),(2,0,960,0,32896),(1,0,160,49152,0),(1,1,168,49280,0),(1,1,168,128,0),(3,0,128,0,0),(3,1,128,0,0))
q=QuantumProgram(3)
q.toffoli(0,1,2)
try:
    compile_plan(q)
except ValueError:
    pass
else:
    raise RuntimeError("unmapped Toffoli")
try:
    run_plan(((1,0,160,49152,0),(3,2,128,0,0)))
except ValueError:
    pass
else:
    raise RuntimeError("invalid plan accepted")
gc.collect()
assert run_plan(plan)==(8,8)
print("V228 Bell digital trace OK")
result(229)
