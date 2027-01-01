// One outstanding Ibex instruction-independent data request.
// OBI-style req/gnt/rvalid, classic 32-bit Wishbone, byte addresses.
module obi_wb(
 input logic clk,rst,req,we,
 input logic [31:0] addr,wdata,
 input logic [3:0] be,
 output logic gnt,rvalid,err,
 output logic [31:0] rdata,
 output logic cyc,stb,wb_we,
 output logic [31:0] wb_addr,wb_wdata,
 output logic [3:0] sel,
 input logic ack,wb_err,
 input logic [31:0] wb_rdata
);
 typedef enum logic [1:0] {IDLE,TRANSFER,RESPONSE} state_t;
 state_t state;
 assign gnt = !rst && req && state==IDLE;
 assign cyc = !rst && state==TRANSFER;
 assign stb = cyc;
 assign rvalid = !rst && state==RESPONSE;
 always_ff @(posedge clk) begin
   if(rst) begin
     state<=IDLE; wb_addr<=0; wb_wdata<=0; wb_we<=0; sel<=0; rdata<=0; err<=0;
   end else case(state)
     IDLE: if(gnt) begin
       wb_addr<=addr; wb_wdata<=wdata; wb_we<=we; sel<=be; state<=TRANSFER;
     end
     TRANSFER: if(ack || wb_err) begin
       rdata<=wb_rdata; err<=wb_err; state<=RESPONSE;
     end
     RESPONSE: begin state<=IDLE; err<=0; end
     default: state<=IDLE;
   endcase
 end
endmodule
