import gc
def backend_test():
    q=fixture_program()
    c=fixture_calibration()
    events,b,v=compile_timeline(q,c)
    assert (b,len(events),v,events[-1][0])==(15,139,5,243024)
    # Invalid request rejected before enqueueing any event.
    try:
        sim_timeline(((1,0,0,0),))
    except ValueError:
        pass
    else:
        raise ValueError("invalid timeline accepted")
    assert rtio_count()==10
    assert sim_timeline(events)==(139,((80,0,0),(88,0,1)))
    assert dc_read(0)==42500 and dc_read(1)==41200
    assert rtio_count()==149
    gc.collect()
    result(217)
backend_test()
