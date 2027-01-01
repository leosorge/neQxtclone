# V2.8 — integration experiment
Pinned upstream lowRISC Ibex: 8dab66b514ab57f9705cfbaaf70d272fa27c58cc (Apache-2.0 upstream).
Ibex RV32IMC, no cache/PMP/secure lockstep. Direct instruction memory port;
data side uses independent simple SystemVerilog one-outstanding OBI/Wishbone bridge
(not the LiteX bridge, which is an alternative for eventual LiteX integration).
64 KiB local RAM, reset vector RAM base + 0x80, bus errors forwarded to Ibex.
Original V2.7 peripheral map unchanged; 0x6000 is a **simulation-only** mailbox.
Firmware tests RV32M/C, RAM byte lanes, ARM, RF, all 48 DC staging/commit/readback,
DDS, laser, oven and SPAD ideal pulses. Harness verifies output enables occurred
and disarm succeeds. Invalid access traps and CSR behavior are pending separate
validation; the original smoke test failed at csrw mtvec on the pinned upstream core.
No physical I/O, RISC-V OS, ARTIQ/RTIO, EEM, DDR3, interrupt timer, timing closure
or FPGA bitstream in this version. RAM init and mailbox are simulation fixtures.
The bridge stalls new grants until the previous response has completed;
no burst or pipelining, same clock domain; not a full OBI specification implementation.
