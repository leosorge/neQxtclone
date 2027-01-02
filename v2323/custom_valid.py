# Deliberately different program, exercising the same Base64 input route
# exposed by the UI. No CPython evaluation in the runner.
q = QuantumProgram(2)
angles = [1024, -2048]
for i in range(len(angles)):
    q.rx(i, angles[i])
q.rz(0, 2048)
q.ry(0, 2048)
q.measure(1)
q.measure(0)
print("CUSTOM_PROTECTED_USER")
