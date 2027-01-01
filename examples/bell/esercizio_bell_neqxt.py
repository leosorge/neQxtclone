"""Compila due circuiti per la V2.17. NON aziona periferiche.
Le funzioni QuantumProgram, fixture_calibration e compile_timeline
sono gia' in memoria nella console del firmware V2.17.
Su PC usare i sorgenti v215/quantum.py e v217/{calibration,backend}.py.
"""
def bell_program(basis):
    q = QuantumProgram(12)
    q.load()
    q.cool()
    q.cool("sideband")
    q.prepare()
    q.shuttle(0, "logic")
    q.h(0)
    q.cnot(0, 1)
    if basis == "X":
        q.h(0)
        q.h(1)
    elif basis != "Z":
        raise ValueError("base X o Z")
    q.measure(0)
    q.measure(1)
    return q

for basis in ("Z", "X"):
    print("BASE", basis, "blocchi, eventi, RZ virtuali, ultimo tick")
    print(sequence_summary(bell_program(basis)))
# Non chiamare q.run() o sim_timeline: esecuzione fisica non disponibile.
