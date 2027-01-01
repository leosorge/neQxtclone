V2.8.1: V2.9 BRAM-compatible RAM view plus mtime/mtimecmp, MSIP and external
machine interrupt. The 64-bit time base increments every FPGA clock cycle;
firmware uses the standard high-word/low-word compare procedure to avoid
partial-update interrupts. Address map 0x7000/04 mtime RO; 08/0c mtimecmp RW;
0x7010 MSIP RW, only aligned 32-bit transactions.
Firmware runs the original peripheral regression, 4 deliberate synchronous
traps (load, store, ECALL, illegal instruction), and timer/software/external
machine IRQ, checking causes and return via MRET. Explicit reset assertion
in the Verilator harness tests whether the earlier CSR failure was reset
related. No FreeRTOS port, hardware interrupt synchronizer or RTIO yet.
