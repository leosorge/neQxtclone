q = QuantumProgram(2)
for i in range(2):
    q.ry(i, 2048)
q.rz(1, 1024)
q.rx(1, -1024)
q.measure(1)
print("ROTATIONS_USER")
