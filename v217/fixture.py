def fixture_program():
    q=QuantumProgram(12)
    q.load()
    q.cool()
    q.cool("sideband")
    q.prepare()
    q.shuttle(0,"logic")
    q.h(0)
    q.cnot(0,1)
    q.measure(0)
    q.measure(1)
    return q
