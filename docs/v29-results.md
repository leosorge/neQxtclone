# V2.9 — actual Artix-7 technology mapping, 2027-01-01
PASS: https://github.com/leosorge/neQxtclone/actions/runs/53131399419
Evidence (netlist, script, log, counts, generated top):
https://github.com/leosorge/neQxtclone/actions/runs/53131399419
Yosys 0.72+165 (890d93049), OSS CAD Suite 2027-01-01, integrated Slang.
Target family xc7, no I/O pads or clock buffers, flattened, no place/route.
Check: 0 problems.

| Resource | Used | XC7A100T capacity | Nominal unused | Used |
|---|---:|---:|---:|---:|
| Logic LUT | 5849 | 63400 | 57551 | 9.23% |
| FF/latch | 5100 (5099 FF + 1 latch) | 126800 | 121700 | 4.02% |
| RAMB36E1 | 16 | 135 | 119 | 11.85% |
| DSP48E1 | 1 | 240 | 239 | 0.42% |

No distributed RAM or SRL cells. Early mapping (run 53131136642) used 11085
logic LUTs plus 4096 RAM128X1D; now RAM is inferred as true dual-port BRAM.
Synthesis view: all outputs exposed, RF monitor is variable. Memory output
registers are now unconditional reads; valid/err unchanged; invalid data
is don't-care. The V2.8 simulation passed, but the modified RAM interface
has not yet been rerun with Verilator. No timing constraint/closure, physical
pin assignments, ARTIQ/RTIO, DDR3/network, actual EEM drivers, OS, or
completed trap/IRQ validation. Free numbers are arithmetic, not physically
verified utilization available in full Kasli gateware.
