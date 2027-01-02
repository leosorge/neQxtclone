"""MicroPython source helper: compact GHZ using native XX + R rotations.
The public program API is unchanged. No hardware calibration is implied.
"""
def ghz(q,n):
    if n not in (3,6,12) or q.n!=n:
        raise ValueError("GHZ size")
    q.h(0)
    # All CNOTs with the same control share the two control-axis rotations.
    # q0 and q6 share DDS, so route the last target via already entangled q1.
    targets=[t for t in range(1,n) if t!=6]
    q.ry(0,2048)
    for t in targets:
        q.xx(0,t,-2048)
        q.rx(t,2048)
    q.ry(0,-2048)
    q.rz(0,2048*len(targets))
    if n==12:
        q.ry(1,2048)
        q.xx(1,6,-2048)
        q.rx(6,2048)
        q.ry(1,-2048)
        q.rz(1,2048)
    return q

q = QuantumProgram(12)
ghz(q,12)
q.rx(0,2048)
q.rx(1,2048)
for i in range(2,12):
    q.ry(i,-2048)
for i in range(12):
    q.measure(i)
print("GHZ12_YYX_USER")
