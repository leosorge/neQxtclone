/* All tests run once during boot in M mode, before FreeRTOS takes over.
 * No privilege transition or untrusted-user sandbox is claimed.
 * TOR [0,RAM_BASE) MMIO RW/NX; RAM text RX; constants R/NX; data/stack RW/NX.
 * L locks permissions for M mode and their CSR boundaries until reset.
 */
.section .text.pmp,"ax",@progbits
.option push
.option norvc
.option norelax
.global nq_pmp_init_test
nq_pmp_init_test:
  csrr a5,mtvec
  la t0,nq_probe_vector
  ori t0,t0,1
  csrw mtvec,t0
  li a0,0
  li a4,0
  li a3,0

  la t0,__ram_base
  srli t0,t0,2
  csrw pmpaddr0,t0
  la t1,__rx_end
  srli t1,t1,2
  csrw pmpaddr1,t1
  la t2,__ro_end
  srli t2,t2,2
  csrw pmpaddr2,t2
  la t3,__stack_top
  srli t3,t3,2
  csrw pmpaddr3,t3
  /* No rule-lock bypass or alternative permission interpretation at reset. */
  csrr t4,0x747
  bnez t4,nq_pmp_fail
  li t4,0x8b898d8b
  csrw pmpcfg0,t4
  csrr t5,pmpcfg0
  bne t4,t5,nq_pmp_fail
  csrr t5,pmpaddr0
  bne t0,t5,nq_pmp_fail
  csrr t5,pmpaddr1
  bne t1,t5,nq_pmp_fail
  csrr t5,pmpaddr2
  bne t2,t5,nq_pmp_fail
  csrr t5,pmpaddr3
  bne t3,t5,nq_pmp_fail
  /* Locked entries and TOR lower-bound registers cannot be rewritten. */
  csrw pmpcfg0,zero
  csrr t5,pmpcfg0
  bne t4,t5,nq_pmp_fail
  csrw pmpaddr1,zero
  csrr t5,pmpaddr1
  bne t1,t5,nq_pmp_fail
  li t0,0x6000
  li t1,0x23210001
  sw t1,0(t0)

  /* Positive controls: load text and constants, read/write/restore data. */
  la t0,nq_pmp_init_test
  lw t1,0(t0)
  la t0,nq_pmp_const
  lw t1,0(t0)
  li t2,0x000f0067
  bne t1,t2,nq_pmp_fail
  la t0,nq_pmp_data
  lw t1,0(t0)
  li t2,0x5a5aa5a5
  sw t2,0(t0)
  lw t3,0(t0)
  bne t2,t3,nq_pmp_fail
  sw t1,0(t0)
  li t0,0x6000
  li t1,0x23210002
  sw t1,0(t0)

  /* Negative controls: expected mcause and mtval plus explicit recovery PC. */
  li a0,7
  li a4,1
  la a1,nq_pmp_init_test
  la a2,1f
  lw t0,0(a1)
  sw t0,0(a1)
  j nq_pmp_fail
1:
  li a4,2
  la a1,nq_pmp_const
  la a2,2f
  lw t0,0(a1)
  sw t0,0(a1)
  j nq_pmp_fail
2:
  li a0,1
  li a4,3
  la a1,nq_pmp_data
  la a2,3f
  jalr t5,0(a1)
  j nq_pmp_fail
3:
  li a4,4
  la a1,nq_pmp_const
  la a2,4f
  jalr t5,0(a1)
  j nq_pmp_fail
4:
  li t0,4
  bne a3,t0,nq_pmp_fail
  csrw mtvec,a5
  li t0,0x6000
  li t1,0x2321600d
  sw t1,0(t0)
  ret

/* Ibex mtvec is 256-byte aligned. No interrupts enabled during boot. */
.balign 256
nq_probe_vector:
  csrr t0,mcause
  bne t0,a0,nq_pmp_fail
  csrr t1,mtval
  bne t1,a1,nq_pmp_fail
  beqz a4,nq_pmp_fail
  addi a3,a3,1
  li t0,0x6000
  li t1,0x23210010
  add t1,t1,a4
  sw t1,0(t0)
  csrw mepc,a2
  mret
nq_pmp_fail:
  li t0,0x6000
  li t1,0xdead2321
  sw t1,0(t0)
5: j 5b
.option pop

/* jalr x0,0(t5): if a forbidden fetch succeeded it returns to the failure
 * branch; the real test must trap instead. Same harmless word in R and RW. */
.section .rodata.nq_pmp_probe,"a",@progbits
.balign 4
nq_pmp_const: .word 0x000f0067
.section .data.nq_pmp_probe,"aw",@progbits
.balign 4
nq_pmp_data: .word 0x000f0067
