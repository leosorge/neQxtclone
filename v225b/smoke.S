/* Bare-metal actual Ibex smoke. Only digital model, no physical actuator. */
.section .text
.globl _start
.option norvc
_start:
  li s0,0x6000
  li s1,0x8000
  li s2,0x9100
  li s3,0x9300
  li s4,0
  li t0,0x9000
  lw t1,0(t0)
  andi t1,t1,2
  beqz t1,fail
  li t1,65
  sw t1,8(t0)
  /* CPU stages all 48 words as atomic rows */
  li t0,0
stage:
  li t1,0x040003e8
  add t1,t1,t0
  slli t2,t0,16
  add t1,t1,t2
  sw t1,0(s2)
  li t1,1032
  add t1,t1,t0
  or t1,t1,t2
  sw t1,4(s2)
  addi t0,t0,1
  li t1,16
  blt t0,t1,stage
  lw t0,8(s2)
  li t1,65535
  bne t0,t1,fail
  /* DDS profile staging, no unqualified DDS actuation. */
  li t0,0x9200
  li t1,100000000
  sw t1,0(t0)
  li t1,0x48d0abcd
  sw t1,4(t0)
  lw t0,4(s3)
  li t1,16
  bne t0,t1,fail
  li a0,0x9000
  li a1,0
  jal ra,event
prep:
  lw t0,0(s3)
  andi t0,t0,32
  beqz t0,prep
  li a0,0x9004
  li a1,512
  jal ra,event
dc_wait:
  lw t0,12(s2)
  andi t0,t0,1
  beqz t0,dc_wait
  li a0,0x9020
  li a1,0
  jal ra,event
adc_wait:
  lw t0,0(s3)
  srli t0,t0,11
  andi t0,t0,1
  bnez t0,adc_wait
  lw t0,16(s3)
  li t1,-1
  bne t0,t1,fail
  li a0,0x9024
  li a1,1
  jal ra,event
  li a0,0x9028
  li a1,0x30000080
  jal ra,event
spad_wait:
  lw t0,0(s3)
  srli t0,t0,15
  andi t0,t0,1
  bnez t0,spad_wait
  lw t0,12(s3)
  beqz t0,fail
  /* Disable candidate via scheduled event. */
  li a0,0x9024
  li a1,0
  jal ra,event
  lw t0,28(s1)
  bnez t0,fail
  li t0,0x225b600d
  sw t0,0(s0)
done: j done
fail:
  li t0,0xdead225b
  sw t0,0(s0)
  j done
event:
  /* 64-bit timestamp, no rollover in this bounded smoke test. */
  lw t0,0(s1)
  addi t0,t0,512
  sw t0,8(s1)
  sw zero,12(s1)
  sw a0,16(s1)
  sw a1,20(s1)
  li t0,1
  sw t0,24(s1)
  addi s4,s4,1
waitevent:
  lw t0,32(s1)
  bne t0,s4,waitevent
  lw t0,28(s1)
  bnez t0,fail
  ret
