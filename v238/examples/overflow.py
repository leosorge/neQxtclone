# Ordinary generic CNOT cascade with the same legal tree: plan exceeds 64.
q=QuantumProgram(12)
q.h(0)
for i in range(1,12):
    if i!=6:
        q.cnot(0,i)
q.cnot(1,6)
for i in range(12):
    q.measure(i)
print("OVERFLOW_USER")
