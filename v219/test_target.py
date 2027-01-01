def qasm219_test():
    import gc
    hdr='OPENQASM 3.0; include "stdgates.inc"; '
    bell=compile_qasm(hdr+'qubit[12] q; bit[2] c; h q[0]; cx q[0],q[1]; c[0]=measure q[0]; c[1]=measure q[1];')
    assert bell.program.summary()==(12,12,1,0,2)
    assert bell.mapping==[(0,0),(1,1)]
    direct=fixture_program()
    assert bell.program.native()==direct.native()[5:]
    e,b,v=qasm_timeline(bell,True)
    assert (b,len(e),v,e[-1][0])==(15,139,5,243024)
    del e,direct,bell
    gc.collect()
    p=compile_qasm(hdr+'/* test */ qubit[2] a; qubit b; bit c; bit[2] d; rx(-3*pi/8) a[0]; ry(pi*3/8) a[1]; p(pi/3) b; barrier a,b; d=measure a; measure b -> c;')
    assert p.program.native()[:3]==(("RX",0,-1536),("RY",1,1536),("RZ",2,1365))
    assert p.mapping==[(0,1),(1,2),(2,0)] and p.approx==1
    del p
    gc.collect()
    p=compile_qasm(hdr+'qubit[3] q; ccx q[0],q[1],q[2];')
    assert len(p.program.native())==77
    try:
        qasm_timeline(p)
    except QASMError:
        pass
    else:
        raise AssertionError("unprofiled pair accepted")
    del p
    gc.collect()
    cases=('qubit[13] q;','qubit[2] q; cx q[0],q[0];','qubit q; rx(pi/0) q;','qubit q; rx(1.2) q;','qubit q; reset q;','qubit q; bit c; c=measure q; x q;','qubit q; bit c; c=measure q; c=measure q;','qubit[2] q; x q[2];','qubit[2] q; cx q,q;','qubit q; if (1) x q;','qubit q; /*')
    for s in cases:
        try:
            compile_qasm(hdr+s)
        except ValueError:
            pass
        else:
            raise AssertionError(s)
    p=compile_qasm(hdr+'qubit[12] q; h q[0];'+''.join('cx q[0],q['+str(i)+'];' for i in range(1,12)))
    assert len(p.program.native())==123
    try:
        p.program.run()
    except RuntimeError:
        pass
    else:
        raise AssertionError("physical execution enabled")
    print("QASM219_TARGET_PASS",123,139,11)
    result(219)
qasm219_test()
