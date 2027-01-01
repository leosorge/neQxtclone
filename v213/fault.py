# C++ test bench drives interlock low, not Python.
assert fault_status() == 1
for fn, args in ((rf_enable, (1,)), (dc_commit, ()), (laser_mask, (1,)),
                 (oven_enable, (1,)), (spad_start, ()), (rtio_sequence, (4096,80))):
    try:
        fn(*args)
    except RuntimeError:
        pass
    else:
        raise ValueError("interlock rejection failed")
result(214)
