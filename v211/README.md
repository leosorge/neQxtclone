# V2.11 — FreeRTOS on Ibex
FreeRTOS-Kernel V11.1.0, pinned dbf70559b27d39c1fdb68dfb9a32140b6a6777a0,
upstream GCC RISC-V port, RV32IMC and CSR instructions. Startup initializes
Ibex vectored mtvec and Smrnmi NMIE. Timer addresses as in V2.8.1. Three
application tasks (control, readout, background), idle task, static queue
and static stacks. No libc/heap dependency; local freestanding memory
functions. The configured 125 MHz clock / 1 kHz OS tick is a simulation
assumption, not hardware timing closure. RTIO retains cycle precision
independent of FreeRTOS task scheduling. No MicroPython or physical PHY
integration yet. Existing V2.10 RTL is unchanged; synthesis counts are
prior hardware results, not a fresh mapping of the firmware-initialized RAM.
