// Project-specific single-clock Wishbone adapter, not native ARTIQ CSR layout.
module rtio_mmio(
 input logic clk,rst,cyc,stb,we,
 input logic [31:0] addr,wdata,
 input logic [3:0] sel,
 output logic ack,err,
 output logic [31:0] rdata,
 output wire event_stb,
 output wire [31:0] event_addr,event_data,
 input wire event_reject,spad_done,
 input wire [3:0] ion_id,
 output wire [63:0] now,
 output logic [31:0] events,
 output logic [63:0] last_event,
 output logic [7:0] errors
);
 logic [63:0] ts,payload,timeout_ts;
 logic [1:0] cmd;
 logic active;
 wire [2:0] o_status,async_error;
 wire [3:0] i_status;
 wire [31:0] i_data;
 wire [63:0] i_timestamp,routed;
 logic legal;
 assign event_addr=routed[63:32];
 assign event_data=routed[31:0];
 rtio_sched rt(.sys_clk(clk),.sys_rst(rst),.cmd,.timestamp(ts),.payload,.timeout_ts,
  .now,.o_status,.i_status,.i_data,.i_timestamp,.event_stb,.event_data(routed),
  .input_stb(spad_done),.input_data(ion_id),.async_error);
 always_comb begin
  legal=1; rdata=0;
  case(addr)
   32'h8000: begin rdata=now[31:0]; if(we) legal=0; end
   32'h8004: begin rdata=now[63:32]; if(we) legal=0; end
   32'h8008: rdata=ts[31:0];
   32'h800c: rdata=ts[63:32];
   32'h8010: rdata=payload[63:32];
   32'h8014: rdata=payload[31:0];
   32'h8018: if(we && (active||o_status[0]||wdata!=1)) legal=0;
   32'h801c: begin rdata={24'b0,errors}; if(we) legal=0; end
   32'h8020: begin rdata=events; if(we) legal=0; end
   32'h8024: begin rdata=last_event[31:0]; if(we) legal=0; end
   32'h8028: begin rdata=last_event[63:32]; if(we) legal=0; end
   32'h802c: rdata=timeout_ts[31:0];
   32'h8030: rdata=timeout_ts[63:32];
   32'h8034: if(we && (active||i_status[2]||wdata!=1)) legal=0;
   32'h8038: begin rdata={28'b0,i_status}; if(we) legal=0; end
   32'h803c: begin rdata=i_data; if(we) legal=0; end
   32'h8040: begin rdata=i_timestamp[31:0]; if(we) legal=0; end
   32'h8044: begin rdata=i_timestamp[63:32]; if(we) legal=0; end
   default: legal=0;
  endcase
 end
 assign ack=cyc&&stb&&legal&&sel==4'hf&&!rst;
 assign err=cyc&&stb&&(!legal||sel!=4'hf)&&!rst;
 always_ff @(posedge clk) begin
  if(rst) begin
   ts<=0;payload<=0;timeout_ts<=0;cmd<=0;active<=0;events<=0;last_event<=0;errors<=0;
  end else begin
   cmd<=0;
   active<=cmd!=0;
   if(active && o_status[1]) errors[0]<=1;
   if(|async_error) errors[3:1]<=errors[3:1]|async_error;
   if(event_stb) begin events<=events+1;last_event<=now; if(event_reject) errors[4]<=1;end
   if(ack&&we) case(addr)
    32'h8008: ts[31:0]<=wdata;
    32'h800c: ts[63:32]<=wdata;
    32'h8010: payload[63:32]<=wdata;
    32'h8014: payload[31:0]<=wdata;
    32'h8018: begin cmd<=1;active<=1;end
    32'h802c: timeout_ts[31:0]<=wdata;
    32'h8030: timeout_ts[63:32]<=wdata;
    32'h8034: begin cmd<=2;active<=1;end
    default: ;
   endcase
  end
 end
endmodule
