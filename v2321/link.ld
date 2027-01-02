/* V2.32.1: distinct ELF load segments and 16-byte PMP TOR boundaries. */
OUTPUT_ARCH(riscv)
ENTRY(_start)
MEMORY { RAM (rwx) : ORIGIN = 0x00100000, LENGTH = 256K }
PHDRS {
  code PT_LOAD FLAGS(5);       /* PF_R | PF_X */
  constants PT_LOAD FLAGS(4);  /* PF_R */
  writable PT_LOAD FLAGS(6);   /* PF_R | PF_W */
}
SECTIONS {
 .vectors ORIGIN(RAM) : { KEEP(*(.vectors)) } > RAM :code
 .text ORIGIN(RAM) + 0x80 : {
   KEEP(*(.text.start)) *(.text .text.*)
   . = ALIGN(16); __rx_end = .;
 } > RAM :code
 .rodata : {
   *(.rodata .rodata.* .srodata .srodata.*)
   . = ALIGN(16); __ro_end = .;
 } > RAM :constants
 .data : {
   . = ALIGN(4); __global_pointer$ = . + 0x800;
   *(.data .data.* .sdata .sdata.*)
 } > RAM :writable
 .bss (NOLOAD) : {
   . = ALIGN(4); __bss_start = .;
   *(.bss .bss.* .sbss .sbss.* COMMON)
   . = ALIGN(4); __bss_end = .;
 } > RAM :writable
 __ram_base = ORIGIN(RAM);
 __stack_top = ORIGIN(RAM) + LENGTH(RAM);
 ASSERT(SIZEOF(.vectors) == 128, "vector size")
 ASSERT(__rx_end > ORIGIN(RAM) + 128 && (__rx_end & 15) == 0, "RX boundary")
 ASSERT(__ro_end > __rx_end && (__ro_end & 15) == 0, "R boundary")
 ASSERT(ADDR(.data) == __ro_end, "unexpected alloc section between R and RW")
 ASSERT(__bss_end <= __stack_top - 2048, "RAM exceeds available size")
 /DISCARD/ : { *(.comment .note .eh_frame .eh_frame.*) }
}
