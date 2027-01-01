OUTPUT_ARCH(riscv)
ENTRY(_start)
MEMORY { RAM (rwx) : ORIGIN = 0x00100000, LENGTH = 256K }
SECTIONS {
 .vectors ORIGIN(RAM) : { KEEP(*(.vectors)) } > RAM
 .text ORIGIN(RAM) + 0x80 : { KEEP(*(.text.start)) *(.text .text.*) } > RAM
 .rodata : { *(.rodata .rodata.* .srodata .srodata.*) } > RAM
 .data : { . = ALIGN(4); __global_pointer$ = . + 0x800; *(.data .data.* .sdata .sdata.*) } > RAM
 .bss (NOLOAD) : { . = ALIGN(4); __bss_start = .; *(.bss .bss.* .sbss .sbss.* COMMON); . = ALIGN(4); __bss_end = .; } > RAM
 __stack_top = ORIGIN(RAM) + LENGTH(RAM);
 ASSERT(SIZEOF(.vectors) == 128, "vector size")
 ASSERT(__bss_end <= __stack_top - 2048, "RAM exceeds available size")
 /DISCARD/ : { *(.comment .note .eh_frame .eh_frame.*) }
}
