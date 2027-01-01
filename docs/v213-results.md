# V2.13 – Five-module MicroPython API and full XC7 logical synthesis

Validated 2027-01-01 on GitHub Actions: [run 53153761100](https://github.com/leosorge/neQxtclone/actions/runs/53153761100), [artifact 18407167451](https://github.com/leosorge/neQxtclone/actions/runs/53153761100/artifacts/18407167451). Tested commit d2241779610ad83436860d7ca3dc348c17f64785.

## Verified operation
- Actual upstream MicroPython 1.26.1 on Ibex RV32IMC and FreeRTOS V11.1.0, unchanged V2.12 RTL, 17 bound C API functions. RF configuration/request/monitor; DC stage/atomic commit/read (48 channels); laser DDS config/mask (12 channels); oven setpoint/request; SPAD config/start/result; RTIO sequence/count/input; fault status. Executable scripts in v213/demo.py and v213/fault.py.
- 9,745,422 cycles, 1,397,130 Wishbone transactions, 74 timer IRQs, 10 RTIO events, zero bus errors. The two five-event groups were spaced exactly 80 ticks internally: 381171–381491 and 7703406–7703726 (step 80). At assumed 125 MHz, 640 ns; no physical timing measurement.
- Atomic DC stage and commit, enable signals checked in RTL monitor, two SPAD readouts exercised, independently driven interlock drop; six enable/commit/start/sequence calls rejected by Python before illegal bus accesses. No raw MMIO, arm, or clear-fault Python API. This is not a certified physical interlock.
- Firmware text/data/BSS 143072/12/72784 bytes; total 215868/262144 bytes (82.35%). 46276 nominal bytes unused, 44228 after 2048-byte startup stack reservation, subject to alignment. BSS includes the 48 KiB MicroPython GC arena and 16 KiB task stack. RWX LOAD warning remains for bare-metal RAM.

## Complete prototype logical map
Yosys synth_xilinx -family xc7; check reports 0 problems, no place or route.
| Resource | Used | XC7A100T nominal | Nominal left |
|---|---:|---:|---:|
| Logic LUT | 6972 | 63400 | — |
| LUT incl. distributed RAM equivalents (58 RAM32M x4) | 7204 | 63400 | 56196 |
| FF/latch | 6530 | 126800 | 120270 |
| BRAM36 | 64 | 135 | 71 |
| DSP48E1 | 1 | 240 | 239 |

No physical EEM drivers, network/DDR3, full ARTIQ native ABI, DMA/DRTIO, UART REPL, storage, safe voltages/current limits, placement/routing or physical timing verification. Firmware API code ranges are digital register codes, not calibrated analog values. Prototype RTIO only executes a predefined five-action group, not a fully general Python scheduler. The C harness alone arms the simulated model.
