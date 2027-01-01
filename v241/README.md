# V2.24.1 — resource optimization
Directory v241 encodes V2.24.1. Independent digital prototype, no physical actuators.
Baseline V2.24 is synthesized again under the same tool flow.
## Changes
* DC stage is 16 rows × 48 bits in one RAM. Each row has one 16-bit code for each of the 3 DAC81416 chips. MMIO writes low 32 bits then indexed high 16 bits; valid mask prevents loading uninitialized memory. Staging writes cannot change data during preload/armed/commit. Partial low word or same-cycle staging write blocks preload. No 768-bit parallel DC input in this top: changed staging contract. Existing rows remain valid after successful commit; reset invalidates all rows. One synchronous prefetch cycle per row, nominally 16 ticks (128 ns at 125 MHz) extra; exact LDAC deadline unchanged.
* One SPI engine for maintenance and runtime profile transport, one duplex 72-bit shift register. Runtime half-period 8 ticks, maintenance half-period 16 ticks; attenuation read retains the 10 us gap with CS asserted. Board routing, update pulse and register payloads retained.
* Maintenance counters sized from maximum delays; SPAD window width matches its existing 28-bit event field. 64-bit RTIO and DC deadlines unchanged.
* Status/shadow remain parallel registers: no unverified RAM conversion; the later Ibex MMIO readback is still needed. Existing FPGA resource estimates are not additive to SoC totals.
## New immediate Wishbone staging addresses
0x9100 write bits [31:0] (DAC1, DAC0); 0x9104 write [19:16] row and [15:0] DAC2; upper bits must be zero. High write requires a pending low word. 0x9108 read 16-bit valid mask; 0x910c read bit0 staging ready and bit1 low word pending. Word accesses only. Writes blocked while transfer prepared or active; no DMA or firmware yet.
RTIO event addresses remain as in ../v224/events.csv. V2.24 digital-only safety limitations remain.
## Tests
RTL regressions on Icarus and Verilator, full Urukul initialization/failure checks, runtime profiles, DC words/LDAC/cancellation/interlocks, ADC, SPAD InputCollector. Test PLL waits accelerated; no actual hardware or post-route timing.
Yosys maps both distributed and block RAM alternatives plus baseline, with the same pinned upstream ARTIQ. Default distributed RAM is a candidate until results compared; selectable RAM_STYLE="block" for BRAM variant. Exact cell counts and logs saved as CI artifacts.
