# V2.32.1 — ELF W^X and PMP
Separate PT_LOAD entries R-X, R--, RW-; reject RWX or mismatched allocated
sections at build. The raw firmware.hex is still one 256 KiB RAM image.
Enable four locked TOR PMP entries in the V2.30 optimized RTL: MMIO RW/NX,
code RX, constants R/NX, data/heap/stack RW/NX. The lock applies to M-mode;
the boot routine checks the four CSR bounds and lock, verifies allowed
loads/stores and deliberately traps four denied accesses (mcause/mtval
checked by a temporary trap handler). It restores the FreeRTOS trap vector
and proves Bell with the same V2.32 firmware services.
The physical FPGA resources have not been re-synthesized; no user-mode
isolation, DMA protection, secure boot, or production safety certification.
The loader writes the script before boot; a pre-boot host can still change
the raw image. Only the implemented RAM and MMIO address range is covered.
