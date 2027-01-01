/* V2.8 CPU smoke test. All MMIO accesses target the simulation only. */
.section .text
.globl _start
.option norvc
_start:
  li s0, 0x6000
  li s1, 0                   /* fault count */
  la t0, trap
  csrw mtvec,t0
  li t0, 6
  li t1, 7
  mul t2,t0,t1
  li t3,42
  bne t2,t3,fail
  .option push
  .option rvc
  c.addi t2,1
  .option pop
  li t3,43
  bne t2,t3,fail
  li t0,0x0010ff00
  li t1,0x11223344
  sw t1,0(t0)
  li t2,0xaa
  sb t2,1(t0)
  lw t3,0(t0)
  li t2,0x1122aa44
  bne t2,t3,fail
  lw t0,0(zero)
  li t1,0x270
  bne t0,t1,fail
  li t0,1
  sw t0,4(zero)             /* ARM */
  li t1,0x1000
  sw t0,0(t1)
  lw t2,0(t1)
  bne t0,t2,fail
  li t0,0x2100
  li t1,40000
  li t2,48
loop_dc:
  sw t1,0(t0)
  addi t0,t0,4
  addi t1,t1,1
  addi t2,t2,-1
  bnez t2,loop_dc
  li t0,0x2000
  li t1,1
  sw t1,0(t0)
  lw t2,4(t0)
  bne t1,t2,fail
  li t0,0x2200
  li t1,40000
  li t2,48
verify_dc:
  lw t3,0(t0)
  bne t1,t3,fail
  addi t0,t0,4
  addi t1,t1,1
  addi t2,t2,-1
  bnez t2,verify_dc
  li t0,0x31b0
  li t1,80000000
  sw t1,0(t0)
  lw t2,0(t0)
  bne t1,t2,fail
  li t0,0x3000
  li t1,0xfff
  sw t1,0(t0)
  lw t2,0(t0)
  bne t1,t2,fail
  li t0,0x4000
  li t1,12000
  sw t1,4(t0)
  lw t2,4(t0)
  bne t1,t2,fail
  li t1,1
  sw t1,0(t0)
  li t0,0x5000
  li t1,8
  sw t1,4(t0)
  li t1,3
  sw t1,8(t0)
  li t1,11
  sw t1,20(t0)
  li t1,1
  sw t1,0(t0)
wait_spad:
  lw t2,24(t0)
  andi t2,t2,2
  beqz t2,wait_spad
  lw t2,12(t0)
  li t3,4
  bne t2,t3,fail
  lw t2,16(t0)
  bnez t2,fail
  /* Exercise bus errors and mret: exact 32-bit faulting instructions. */
  li t0,0x9000
  lw t1,0(t0)                /* load access fault, mcause 5 */
  li t0,0x3000
  sb zero,0(t0)              /* partial MMIO write, mcause 7 */
  li t1,2
  bne s1,t1,fail
  sw zero,4(zero)            /* disarm */
  li t0,0x1000
  lw t1,0(t0)
  bnez t1,fail
  li t0,0x600dcafe
  sw t0,0(s0)
done: j done
fail:
  li t0,0xdeadbeef
  sw t0,0(s0)
  j done

/* mtvec base aligned to 256 bytes: 0x100080+0x380=0x100400 */
.org 0x380
trap:
  csrr t4,mcause
  beqz s1,first_trap
  li t5,7
  bne t4,t5,fail
  j resume
first_trap:
  li t5,5
  bne t4,t5,fail
resume:
  addi s1,s1,1
  csrr t4,mepc
  addi t4,t4,4
  csrw mepc,t4
  mret
