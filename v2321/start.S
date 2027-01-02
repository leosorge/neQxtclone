/* Ibex reset at 0x100080; mtvec requires 256-byte alignment, vectored. */
.section .vectors,"ax",@progbits
.option push
.option norvc
.option norelax
.global vectors
vectors:
.rept 32
 j freertos_risc_v_trap_handler
.endr
.option pop
.section .text.start,"ax",@progbits
.option push
.option norelax
.globl _start
_start:
  csrci mstatus,8
  csrw mie,zero
  la sp,__stack_top
  la gp,__global_pointer$
  la t0,vectors
  ori t0,t0,1
  csrw mtvec,t0
  /* Smrnmi NMIE resets to 0 on pinned Ibex; all IRQs are gated by it. */
  csrsi 0x744,8
  la t0,__bss_start
  la t1,__bss_end
1: bgeu t0,t1,2f
  sw zero,0(t0)
  addi t0,t0,4
  j 1b
2: call nq_pmp_init_test
  call main
  li t0,0x6000
  li t1,0xdead0001
  sw t1,0(t0)
3: j 3b
.option pop
