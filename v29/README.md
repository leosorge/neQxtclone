# V2.9 — full digital SoC technology mapping
Uses the V2.8 verified CPU and peripheral RTL, same pinned upstream Ibex, 64 KiB
RAM, and bridge. The generated top exposes all internal DC/DDS/oven/RF/ion
outputs, and the RF monitor becomes a variable input instead of a constant.
Simulation diagnostics/mailbox remain, so this is a conservative digital
resource experiment, not final gateware. No I/O pad insertion or clock buffer,
physical EEM/ARTIQ/RTIO, DDR3/network controller, FreeRTOS/MicroPython or timing.
Yosys with Slang maps SystemVerilog to xc7 primitives. Results count actual
mapped cells, not occupied slices after routing. LUTRAM/SRL need physical LUTs
beyond logic LUTs. RAMB18E1 counts as half a RAMB36E1, packing not guaranteed.
Device capacity: XC7A100T-3FGG484E (Kasli v2), 63,400 LUTs, 126,800 FF,
135 RAMB36, 240 DSP48. See M-Labs Kasli datasheet:
https://m-labs.hk/docs/sinara-datasheets/1124.pdf
AMD 7-series product table for capacities:
https://www.avnet.com/opasdata/d120001/medias/docus/3/%24v2/Xilinx_Artix7-Product-Table.pdf
Synthesis-export-only compatibility adjustment: the pinned upstream Ibex top
declares the unused no-scramble lint reduction with a variable initializer
referencing input nets. Elaboration rejects this; the export converts it to a
wire declaration. It has no functional consumers. The pinned checkout and
V2.8 simulation remain unchanged.
First successful mapping exposed 4096 RAM128X1D distributed-memory primitives
and no BRAM. The updated synthesis view explicitly registers both synchronous
memory reads without reset/mux on the RAM output, retaining the original
valid/err protocol (invalid data is don't-care), and requires BRAM inference.
