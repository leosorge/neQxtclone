import gc
def backend_test():
    q=fixture_program()
    b,n,r=sequence_summary(q)
    assert b==15 and n==139 and r==5
    i=0
    ev=0
    measurements=[]
    saw_phase=False
    for op,e in sequence_plan(q):
        if op[0]=="RY" and op[1]==0 and op[2]==PI//2 and not saw_phase:
            assert e[4][3]==49152
            saw_phase=True
        if e:
            i+=1
            ev+=sim_batch(i,e)
            if op[0]=="MEASURE":
                measurements.append(sim_spad())
    assert saw_phase
    assert ev==n and i==b
    assert measurements==[(80,0,0),(80,0,1)]
    assert dc_read(0)==42500 and dc_read(1)==41200
    assert rtio_count()==10+n
    # RF remains requested all along; interlock subsequently disarms in the testbench.
    gc.collect()
    result(216)
backend_test()
