# V2.10 — validated upstream ARTIQ RTIO prototype (2027-01-01)
PASS: https://github.com/leosorge/neQxtclone/actions/runs/53148927094
Evidence: https://github.com/leosorge/neQxtclone/actions/runs/53148927094/artifacts/18405487005
Verilator: 2481 cycles, 283 Wishbone transactions, 2 deliberate access faults,
4 synchronous traps, 3 IRQs, 5 actual RTIO events, SPAD timestamps. Event ticks:
2038, 2118, 2198, 2278, 2358 (80 clock ticks exact separation).
The firmware checks both SPAD completion entries, actual peripheral updates
and RTIO error flags. At hypothetical 125 MHz the interval would be 640 ns;
no timing closure or hardware measurement.

Yosys xc7 mapping, check 0 problems:
| Resource | Used | Nominal capacity | Nominal remaining |
|---|---:|---:|---:|
| Logic LUTs | 7063 | 63400 | |
| RAM32M | 58 | | |
| LUT equivalent incl. distributed RAM | 7295 | 63400 | 56105 |
| FF/latch | 6514 | 126800 | 120286 |
| RAMB36E1 | 16 | 135 | 119 |
| DSP48E1 | 1 | 240 | 239 |

RAM32M occupies 4 LUTs per primitive per AMD UG474:
https://docs.amd.com/r/en-US/ug474_7Series_CLB/Distributed-RAM-SLICEM-Only
Thus 58 * 4 = 232 additional LUTs, 11.51% nominal LUT use including LUTRAM.
Relative to V2.9: +1214 logic LUTs, +232 LUTRAM-equivalent LUTs, +1414
FF/latches, unchanged BRAM/DSP; this includes both IRQ/timer and RTIO.

Two SED lanes of depth 16, one active channel and an unused second channel
required by upstream Migen memory depth; InputCollector timestamped 4-bit SPAD
completion channel. All clocks share one clock; only one peripheral write per
tick. Custom Wishbone bridge and firmware do not implement e.g. native
ARTIQ kernel ABI, Core CSR, DMA/DRTIO, Ethernet/DDR3, physical EEM PHY or safety.
Full Kasli resources and timing after physical integration remain unverified.
