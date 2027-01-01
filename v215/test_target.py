# Executed by the actual MicroPython VM, not by the host.
import gc
def quantum_target_test():
    q=QuantumProgram(12)
    q.load()
    q.cool()
    q.cool("sideband")
    q.prepare()
    q.shuttle(0,"logic")
    q.h(0)
    q.cnot(0,1)
    q.toffoli(0,1,2)
    q.measure(0)
    q.measure(1)
    q.measure(2)
    ops=q.native()
    assert len(ops)==98
    assert q.summary()==(12, 83, 7, 5, 3)
    assert ops[0]==("LOAD",12)
    assert ops[-1]==("MEASURE",2)
    assert ops[5]==("RZ",0,PI)
    assert ops[6]==("RY",0,PI//2)
    for k in range(12):
        s=QuantumProgram(12)
        s.x(k)
        s.y(k)
        s.z(k)
        assert s.native()==(("RX",k,PI),("RY",k,PI),("RZ",k,PI))
    for fn,args in ((q.rx,(12,PI)),(q.xx,(0,0,PI)),(q.toffoli,(0,1,1)),
                    (q.ry,(0,PI*9)),(q.shuttle,(0,""))):
        before=len(q.native())
        try:
            fn(*args)
        except ValueError:
            pass
        else:
            raise ValueError("validation failed")
        assert len(q.native())==before
    s=QuantumProgram(12)
    for i in range(MAX_OPS-1):
        s.rz(0,0)
    try:
        s.h(0)
    except ValueError:
        pass
    else:
        raise ValueError("length validation failed")
    assert len(s.native())==MAX_OPS-1
    try:
        q.run()
    except RuntimeError:
        pass
    else:
        raise ValueError("uncalibrated execution allowed")
    gc.collect()
    print("V215 TARGET PASS")
    result(215)
quantum_target_test()
