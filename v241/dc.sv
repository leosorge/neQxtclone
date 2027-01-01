// V2.22 logical EEM adapter, no physical LVDS or safety-certified interlock.
// SPI snapshot preload then independent, explicitly timestamped LDAC commit.
// All pins here represent logic after/before external level transceivers.
module dc241 #(parameter RAM_STYLE="distributed")(
 input wire clk,rst,permit,configured,preload,arm,
 input wire stage_write,input wire [3:0] stage_row,input wire [47:0] stage_data,
 output wire stage_ready,output reg [15:0] stage_valid,
 input wire [63:0] now_tick,commit_tick,
 output reg busy,prepared,armed,done,fault,
 output reg cs_n,sclk,ldac_n,
 output wire [2:0] sdi
);
 (* ram_style=RAM_STYLE *) reg [47:0] bank[0:15];
 reg [47:0] row_data;
 // Sequential write + synchronous read; no reset on RAM data. Valid bits protect uninitialized rows.
 assign stage_ready=!rst&&!fault&&!busy&&!prepared&&!armed;
 always @(posedge clk)begin
   if(stage_write&&stage_ready) bank[stage_row]<=stage_data;
   row_data<=bank[channel];
 end
 always @(posedge clk)if(rst)stage_valid<=0;else if(stage_write&&stage_ready)stage_valid[stage_row]<=1;
 reg [23:0] sh0,sh1,sh2;
 reg [3:0] channel;
 reg [4:0] bitnum;
 reg [3:0] ticks;
 reg [3:0] state;
 reg [63:0] deadline;
 localparam IDLE=0,LOAD=1,HIGH=2,LOW=3,GAP=4,WAIT=5,LATCH=6,PREFETCH=7;
 assign sdi={sh2[23],sh1[23],sh0[23]};
 always @(posedge clk) begin
   if(rst) begin
     busy<=0;prepared<=0;armed<=0;done<=0;fault<=0;cs_n<=1;sclk<=1;ldac_n<=1;
     sh0<=0;sh1<=0;sh2<=0;channel<=0;bitnum<=0;ticks<=0;state<=IDLE;deadline<=0;
   end else begin
     done<=0;
     if(!fault && ((!permit || !configured) && (busy||prepared||armed||preload||arm) ||
        (preload&&(state!=IDLE||arm||stage_valid!=16'hffff||stage_write)) || (arm&&(state!=WAIT||armed||commit_tick<=now_tick)))) begin
       fault<=1;busy<=0;prepared<=0;armed<=0;cs_n<=1;sclk<=1;ldac_n<=1;state<=IDLE;
     end else if(!fault) case(state)
       IDLE: if(preload) begin channel<=0;busy<=1;state<=PREFETCH;end
       PREFETCH: state<=LOAD;
       LOAD: begin
         sh0<={4'b0001,channel,row_data[15:0]};
         sh1<={4'b0001,channel,row_data[31:16]};
         sh2<={4'b0001,channel,row_data[47:32]};
         cs_n<=0;sclk<=1;bitnum<=0;ticks<=7;state<=HIGH;
       end
       HIGH: if(ticks==0) begin sclk<=0;ticks<=7;state<=LOW;end else ticks<=ticks-1;
       LOW: if(ticks==0) begin
         sclk<=1;
         if(bitnum==23) begin ticks<=7;state<=GAP;end
         else begin sh0<=sh0<<1;sh1<=sh1<<1;sh2<=sh2<<1;bitnum<=bitnum+1;ticks<=7;state<=HIGH;end
       end else ticks<=ticks-1;
       GAP: if(!cs_n) begin
         if(ticks==0) begin cs_n<=1;ticks<=7;end else ticks<=ticks-1;
       end else if(ticks==0) begin
         if(channel==15) begin busy<=0;prepared<=1;state<=WAIT;end
         else begin channel<=channel+1;state<=PREFETCH;end
       end else ticks<=ticks-1;
       WAIT: if(arm) begin deadline<=commit_tick;armed<=1;end
         else if(armed) begin
           if(now_tick==deadline) begin ldac_n<=0;ticks<=7;busy<=1;prepared<=0;armed<=0;state<=LATCH;end
           else if(now_tick>deadline) begin fault<=1;prepared<=0;armed<=0;state<=IDLE;end
         end
       LATCH: if(ticks==0) begin ldac_n<=1;done<=1;busy<=0;state<=IDLE;end else ticks<=ticks-1;
       default: begin state<=IDLE;fault<=1;busy<=0;prepared<=0;armed<=0;cs_n<=1;sclk<=1;ldac_n<=1;end
     endcase
   end
 end
endmodule

