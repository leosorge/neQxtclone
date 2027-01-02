# V2.27 — MicroPython to single-owner RTIO service
Pinned MicroPython minimal embed port on actual FreeRTOS/Ibex Verilator
simulation. It compiles Python source at runtime, performs DC48, ADC and
SPAD via the V2.26b queue, validates input ranges, rejects uninitialized DDS,
prints over UART, and rejects a new request after interlock loss. No direct
actuator or raw register interface from Python. The C service remains the
sole RTIO owner. DDS initialization/full profile transfer continues to be
verified separately in RTL; no physical board or ion experiments.
CI pending. Real-time multi-event scheduling/compiler, full DDS integration,
and hardware calibration remain subsequent steps.
