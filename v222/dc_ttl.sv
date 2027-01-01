// V2.22 logical EEM adapter, no physical LVDS or safety-certified interlock.
// SPI snapshot preload then independent, explicitly timestamped LDAC commit.
// All pins here represent logic after/before external level transceivers.
module dc222(
 input wire clk,rst,permit,configured,preload,arm,
 input wire [767:0] codes,
 input wire [63:0] now_tick,commit_tick,
 output reg busy,prepared,armed,done,fault,
 output reg cs_n,sclk,ldac_n,
 output wire [2:0] sdi
);
 reg [767:0] snapshot;
 reg [23:0] sh0,sh1,sh2;
 reg [3:0] channel;
 reg [4:0] bitnum;
 reg [3:0] ticks;
 reg [3:0] state;
 reg [63:0] deadline;
 localparam IDLE=0,LOAD=1,HIGH=2,LOW=3,GAP=4,WAIT=5,LATCH=6;
 assign sdi={sh2[23],sh1[23],sh0[23]};
 always @(posedge clk) begin
   if(rst) begin
     busy<=0;prepared<=0;armed<=0;done<=0;fault<=0;cs_n<=1;sclk<=1;ldac_n<=1;
     snapshot<=0;sh0<=0;sh1<=0;sh2<=0;channel<=0;bitnum<=0;ticks<=0;state<=IDLE;deadline<=0;
   end else begin
     done<=0;
     if(!fault && ((!permit || !configured) && (busy||prepared||armed||preload||arm) ||
        (preload&&(state!=IDLE||arm)) || (arm&&(state!=WAIT||armed||commit_tick<=now_tick)))) begin
       fault<=1;busy<=0;prepared<=0;armed<=0;cs_n<=1;sclk<=1;ldac_n<=1;state<=IDLE;
     end else if(!fault) case(state)
       IDLE: if(preload) begin snapshot<=codes;channel<=0;busy<=1;state<=LOAD;end
       LOAD: begin
         sh0<={4'b0001,channel,snapshot[channel*16+:16]};
         sh1<={4'b0001,channel,snapshot[(16+channel)*16+:16]};
         sh2<={4'b0001,channel,snapshot[(32+channel)*16+:16]};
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
         else begin channel<=channel+1;state<=LOAD;end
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

// 2118: one 4-channel input bank, one 4-channel output bank.
// IN0 conditioned SPAD, IN1 current OK, IN2 temp OK, IN3 watchdog OK.
// OUT0 oven enable candidate; remaining outputs held low.
// Local autonomous regulator determines current: no DAC/power PWM here.
module ttl222(
 input wire clk,rst,permit,oven_configured,oven_request,
 input wire [3:0] ttl_in,
 output wire [3:0] ttl_out,
 output wire spad_pulse,oven_enable_candidate
);
 (* ASYNC_REG="TRUE" *) reg [3:0] meta,sync;
 reg prev;
 always @(posedge clk) if(rst) begin meta<=0;sync<=0;prev<=0;end
 else begin meta<=ttl_in;sync<=meta;prev<=sync[0];end
 assign spad_pulse=sync[0]&&!prev&&!rst;
 assign oven_enable_candidate=!rst&&permit&&oven_configured&&oven_request&&(&sync[3:1]);
 // Intentionally NOT connected to an actuating pin; external independent fail-safe required.
 assign ttl_out=4'b0;
endmodule

module adapter222(
 input wire clk,rst,permit,dc_configured,preload,arm,
 input wire [767:0] codes,
 input wire [63:0] now_tick,commit_tick,
 input wire oven_configured,oven_request,
 input wire [3:0] ttl_in,
 output wire [3:0] ttl_out,
 output wire [5:0] dc_eem_out,
 output wire busy,prepared,armed,done,fault,spad_pulse,oven_enable_candidate,
 output wire rf_gate,output wire [11:0] laser_gate
);
 wire cs_n,sclk,ldac_n;wire [2:0] sdi;
 // EEM logical pair indices 0..5: SCLK, CS_N, LDAC_N, SDI0/1/2.
 assign dc_eem_out={sdi,ldac_n,cs_n,sclk};
 assign rf_gate=0;assign laser_gate=0;
 dc222 dc(.clk(clk),.rst(rst),.permit(permit),.configured(dc_configured),.preload(preload),.arm(arm),
 .codes(codes),.now_tick(now_tick),.commit_tick(commit_tick),.busy(busy),.prepared(prepared),.armed(armed),.done(done),.fault(fault),
 .cs_n(cs_n),.sclk(sclk),.ldac_n(ldac_n),.sdi(sdi));
 ttl222 ttl(.clk(clk),.rst(rst),.permit(permit),.oven_configured(oven_configured),.oven_request(oven_request),.ttl_in(ttl_in),
 .ttl_out(ttl_out),.spad_pulse(spad_pulse),.oven_enable_candidate(oven_enable_candidate));
endmodule
