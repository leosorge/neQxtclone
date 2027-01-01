# V2.11 — validated FreeRTOS on Ibex (2027-01-01)
PASS: https://github.com/leosorge/neQxtclone/actions/runs/53151296969
Evidence: https://github.com/leosorge/neQxtclone/actions/runs/53151296969/artifacts/18406935462
FreeRTOS-Kernel V11.1.0, dbf70559b27d39c1fdb68dfb9a32140b6a6777a0;
native GCC RISC-V port, GCC 13.2.0, Verilator on unchanged V2.10 RTL.
3 static application tasks + idle, static queue, timer preemption (background
never yields), external IRQ, actual 5 timed ARTIQ SED operations and SPAD result.
597766 simulated cycles, 4 timer IRQ rising edges, 100955 Wishbone transactions,
0 bus errors. Event ticks 84067, 84147, 84227, 84307, 84387 (80 ticks apart).
Firmware reported success after checking queue data, background progress, tick
count, external IRQ count, SPAD data and peripheral values, RTIO error flags,
stack watermark and disarm. RTL harness independently checked output states.

GNU size: text 6960 bytes (including vectors), data 12, BSS 6768,
total 13740 bytes, 21.0% of 65536 B onboard simulated BRAM. BSS includes
static task/ISR stacks, queue, kernel variables. 2 KiB startup stack reserve
checked by linker, leaving nominally 49748 bytes after that reserve.
No heap allocated; not yet MicroPython memory sizing.
Earlier run hit breakpoint because GCC compiled C dereference of address zero;
explicit RISC-V lw for the SYS ID resolved it. Startup enables Smrnmi NMIE,
vectored mtvec, uses mtime/mtimecmp. Linker reports RWX LOAD warning: unified
read/write/execute RAM model, no MPU/PMP isolation or secured boot.

No new HDL logic added; previous V2.10 mapped utilization remains the baseline,
not a new synthesis measurement for firmware-initialized RAM. 125 MHz and
1 kHz OS tick are configured assumptions, not physical timing closure.
No real hardware, physical EEM, DDR3, MicroPython or full ARTIQ runtime.
