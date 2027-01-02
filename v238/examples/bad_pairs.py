# Check every same-DDS pair on the embedded compiler before attempting a rejected program.
for a in range(6):
    t = QuantumProgram(12)
    t.xx(a, a+6, 2048)
    try:
        compile_plan(t)
    except ValueError:
        pass
    else:
        raise RuntimeError("collision accepted")
print("SIX_COLLISIONS_REJECTED")
q = QuantumProgram(12)
q.rx(0, 2048)
q.xx(0, 6, 2048)
