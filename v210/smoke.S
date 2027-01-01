/* V2.8 CPU smoke test. All MMIO accesses target the simulation only. */
.section .text
.globl _start
.option norvc
_start:
  li s0, 0x6000
  li s1,0
  li s2,0
  li s3,0
  li s4,0
  la t0,vectors
  csrw mtvec,t0
  csrr t1,mtvec
  andi t1,t1,-4
  bne t0,t1,fail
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
  /* Exact faulting 32-bit instructions; trap handler increments mepc. */
  li t0,0x9000
  lw t1,0(t0)
  li t0,0x3000
  sb zero,0(t0)
  ecall
  .word 0xffffffff
  li t0,4
  bne s1,t0,fail

  /* Schedule timer, enable software/timer/external machine interrupts. */
  li s5,0x7000
  lw t0,0(s5)
  addi t0,t0,128
  sw t0,8(s5)
  sw zero,12(s5)
  li t0,0x888
  csrw mie,t0
  /* Ibex implements Smrnmi: NMIE resets to zero and gates all IRQs. */
  csrsi 0x744,8
  csrsi mstatus,8
wait_timer:
  beqz s2,wait_timer
  li t0,1
  bne s2,t0,fail
  sw t0,16(s5)
wait_sw:
  beqz s3,wait_sw
  bne s3,t0,fail
  li t0,0x1234
  sw t0,0(s0)
wait_ext:
  beqz s4,wait_ext
  li t0,1
  bne s4,t0,fail
  csrci mstatus,8
  csrw mie,zero
  jal ra,rtio_test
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

/* Boot text is at 0x100080; align vector base to 0x100400. */
.org 0x380
vectors:
.rept 32
  j handler
.endr
handler:
  csrr t3,mcause
  li t4,0x80000007
  beq t3,t4,timer_irq
  li t4,0x80000003
  beq t3,t4,soft_irq
  li t4,0x8000000b
  beq t3,t4,ext_irq
  beqz s1,load_fault
  li t4,1
  beq s1,t4,store_fault
  li t4,2
  beq s1,t4,call_fault
  li t4,3
  bne s1,t4,fail
  li t4,2
  j sync_check
load_fault: li t4,5
  j sync_check
store_fault: li t4,7
  j sync_check
call_fault: li t4,11
sync_check:
  bne t3,t4,fail
  addi s1,s1,1
  csrr t3,mepc
  addi t3,t3,4
  csrw mepc,t3
  mret
timer_irq:
  li t3,-1
  sw t3,12(s5)
  addi s2,s2,1
  mret
soft_irq:
  sw zero,16(s5)
  addi s3,s3,1
  mret
ext_irq:
  li t3,0x1235
  sw t3,0(s0)
  addi s4,s4,1
  mret

/* Send timed MMIO writes through the actual upstream ARTIQ SED. */
rtio_test:
  li s7,0x8000
  lw s6,0(s7)
  addi s6,s6,512
  li t0,0x1000
  li t1,0
  jal s9,submit
  addi s6,s6,80
  li t0,0x2000
  li t1,1
  jal s9,submit
  addi s6,s6,80
  li t0,0x3000
  li t1,0
  jal s9,submit
  addi s6,s6,80
  li t0,0x4000
  li t1,0
  jal s9,submit
  addi s6,s6,80
  li t0,0x5000
  li t1,1
  jal s9,submit
rt_wait:
  lw t0,32(s7)
  li t1,5
  bne t0,t1,rt_wait
  lw t0,28(s7)
  bnez t0,fail
  lw t0,36(s7)
  sub t0,t0,s6
  li t1,8
  bgeu t0,t1,fail
  /* The original and timed SPAD measurements yield two timestamped inputs. */
  li s8,2
rt_read:
  lw t0,0(s7)
  addi t0,t0,128
  sw t0,44(s7)
  sw zero,48(s7)
  li t0,1
  sw t0,52(s7)
rt_iwait:
  lw t0,56(s7)
  andi t1,t0,4
  bnez t1,rt_iwait
  bnez t0,fail
  lw t0,60(s7)
  li t1,11
  bne t0,t1,fail
  addi s8,s8,-1
  bnez s8,rt_read
  /* Check outputs are really off and DC commit advanced the epoch. */
  li t0,0x1000
  lw t1,0(t0)
  bnez t1,fail
  li t0,0x3000
  lw t1,0(t0)
  bnez t1,fail
  li t0,0x4000
  lw t1,0(t0)
  bnez t1,fail
  li t0,0x2000
  lw t1,4(t0)
  li t2,2
  bne t1,t2,fail
  ret
submit:
  sw s6,8(s7)
  sw zero,12(s7)
  sw t0,16(s7)
  sw t1,20(s7)
  li t0,1
  sw t0,24(s7)
  jr s9
