`timescale 1ns/1ps
module timer_test;
 reg clk=0; always #4 clk=~clk;
 reg rst=1,cyc=0,stb=0,we=0;
 reg [31:0] addr=0,wdata=0;reg [3:0] sel=15;
 reg [63:0] tsc;
 always @(posedge clk) if(rst)tsc<=0;else tsc<=tsc+1;
 wire aa,ae,ai,asw,ba,be,bi,bsw;wire [31:0] ar,br;
 neqxt_timer a(.clk,.rst,.cyc,.stb,.we,.addr,.wdata,.sel,.ack(aa),.err(ae),.rdata(ar),.irq_timer(ai),.irq_software(asw));
 neqxt_timer_shared b(.clk,.rst,.cyc,.stb,.we,.addr,.wdata,.sel,.rtio_time(tsc),.ack(ba),.err(be),.rdata(br),.irq_timer(bi),.irq_software(bsw));
 task check;
  begin #1;if({aa,ae,ai,asw,ar}!=={ba,be,bi,bsw,br})$fatal(1,"timer mismatch at %h",addr);end
 endtask
 task bus(input bit w,input [31:0] a0,d,input [3:0] lanes);
  begin @(negedge clk);cyc=1;stb=1;we=w;addr=a0;wdata=d;sel=lanes;check;
  @(posedge clk);check;@(negedge clk);cyc=0;stb=0;check;end
 endtask
 initial begin
  repeat(3)@(negedge clk);rst=0;check;
  bus(0,'h7000,0,15);bus(0,'h7004,0,15);
  bus(1,'h7008,40,15);bus(1,'h700c,0,15);
  repeat(60)begin @(negedge clk);check;end
  if(!ai)$fatal(1,"timer IRQ not asserted");
  bus(1,'h7010,1,15);if(!asw)$fatal(1,"SW IRQ not asserted");
  bus(1,'h7010,0,15);bus(1,'h700c,1,15);if(ai)$fatal(1,"IRQ not cleared");
  bus(0,'h7008,0,15);bus(0,'h700c,0,15);
  bus(1,'h7000,0,15);bus(0,'h7014,0,15);bus(1,'h7008,0,3);
  @(negedge clk);rst=1;repeat(2)@(negedge clk);check;rst=0;check;
  bus(0,'h7000,0,15);bus(0,'h7004,0,15);
  $display("PASS shared 64-bit timer equivalence (MMIO, interrupts, reset)");$finish;
 end
endmodule
