# V2.28 — OpenQASM / native gate compiler to integrated RTIO

Reuse V2.15 logical decomposition and V2.19 OpenQASM subset, compiling
a bounded plan (64 records) in MicroPython. Virtual RZ tracked per ion.
The two-ion **synthetic-only** fixture uses two DDS channels per single
rotation and four for XX(0,1); all physical gates stay tied off.
Other addressed ions/pairs (including Toffoli requiring a third ion) are
rejected before execution. No physical MS calibration or fidelity claim.
Terminal SPAD measurements yield artificial counts, **not Bell samples**.

One immutable batch is sent via FreeRTOS to the sole owner of RTIO. Full
preflight validation, all four Urukul boards initialized, profile staging
and readback through the existing driver. For each pulse, all start/end
edges and SPAD start are enqueued before onset; pulse width is timestamped
in hardware. Gaps *between* pulses remain variable while staging profiles
with the CPU/RTOS, not a fully continuous globally timed circuit.
Previous DC/ADC and fault checks are retained; InputCollector results are
drained and checked. Independent C++ SPI slave and expected profile/phase,
mask, pulse-width, SPAD and interlock regression. Hardware remains absent.

CI pending for first commit. No BOM modification; report firmware size.
