// Simple mtime/mtimecmp + MSIP, five aligned 32-bit Wishbone registers.
module neqxt_timer_shared(
 input logic clk,rst,cyc,stb,we,
 input wire [63:0] rtio_time,
 input logic [31:0] addr,wdata,
 input logic [3:0] sel,
 output logic ack,err,
 output logic [31:0] rdata,
 output logic irq_timer,irq_software
);
 wire [63:0] mtime=rtio_time;
 logic [63:0] mtimecmp;
 logic msip;
 logic legal;
 assign irq_timer=mtime>=mtimecmp;
 assign irq_software=msip;
 always_comb begin
   legal=1; rdata=0;
   case(addr)
     32'h7000: begin rdata=mtime[31:0]; if(we) legal=0; end
     32'h7004: begin rdata=mtime[63:32]; if(we) legal=0; end
     32'h7008: rdata=mtimecmp[31:0];
     32'h700c: rdata=mtimecmp[63:32];
     32'h7010: rdata={31'b0,msip};
     default: legal=0;
   endcase
 end
 assign ack=cyc&&stb&&legal&&sel==4'hf&&!rst;
 assign err=cyc&&stb&&(!legal||sel!=4'hf)&&!rst;
 always_ff @(posedge clk) begin
   if(rst) begin mtimecmp<='1;msip<=0;end
   else begin
     if(ack&&we) case(addr)
       32'h7008: mtimecmp[31:0]<=wdata;
       32'h700c: mtimecmp[63:32]<=wdata;
       32'h7010: msip<=wdata[0];
       default: ;
     endcase
   end
 end
endmodule
