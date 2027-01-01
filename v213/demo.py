# Executed by the actual MicroPython VM on Ibex. All codes are simulated.
# C harness arms the simulated peripheral bank before this script.
def rejects_value(fn, args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError("range check failed")

rejects_value(rf_config, (0,))
rejects_value(dc_stage, (48, 1))
rejects_value(laser_config, (12, 10, 0, 0))
rejects_value(laser_mask, (4096,))
rejects_value(oven_config, (65536,))
rejects_value(spad_config, (12, 8, 3))
rejects_value(rtio_sequence, (1, 80))
assert rf_config(34000000) == 34000000
assert rf_monitor() == 0x12345678
rf_enable(1)
for i in range(48):
    dc_stage(i, 41000 + i)
assert dc_read(0) == 40000
assert dc_commit() == 3
assert dc_read(0) == 41000 and dc_read(47) == 41047
for i in range(12):
    laser_config(i, 70000000+i, 100+i, 200+i)
laser_mask(3)
assert oven_config(1234) == 1234
oven_enable(1)
spad_config(7, 8, 3)
dc_stage(0, 42000)
assert rtio_count() == 5
rtio_sequence(4096, 80)
delay_ticks(2)
assert rtio_count() == 10
assert dc_read(0) == 42000
assert spad_result() == (4, 0, 7)
assert rtio_input() == 7
# Also exercise direct SPAD start, consume result & event.
spad_config(2, 8, 5)
spad_start()
delay_ticks(2)
assert spad_result() == (4, 1, 2)
assert rtio_input() == 2
assert fault_status() == 0
print("V2.13: 5 modules + RTIO PASS")
result(213)
