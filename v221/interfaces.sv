// V2.21 digital interface prototype. No pinout, no permission to drive actual hardware.
// DAC81416: three parallel chips, 24-bit writes, falling-edge sampling.
module dc221(
 input wire clk,rst,permit,configured,commit,
 input wire [767:0] codes,
 output reg busy,done,fault,
 output reg cs_n,sclk,ldac_n,
 output wire [2:0] sdi
);
 reg [767:0] snapshot;
 reg [23:0] sh0,sh1,sh2;
 reg [3:0] channel;
 reg [4:0] bitnum;
 reg [3:0] ticks;
 reg [2:0] state;
 localparam IDLE=0,LOAD=1,HIGH=2,LOW=3,GAP=4,LATCH=5;
 assign sdi={sh2[23],sh1[23],sh0[23]};
 always @(posedge clk) begin
   if(rst) begin
     busy<=0;done<=0;fault<=0;cs_n<=1;sclk<=1;ldac_n<=1;
     snapshot<=0;sh0<=0;sh1<=0;sh2<=0;channel<=0;bitnum<=0;ticks<=0;state<=IDLE;
   end else begin
     done<=0;
     if((busy && (!permit || !configured || commit)) || (commit&&!busy&&(!permit||!configured))) begin
       fault<=1;busy<=0;cs_n<=1;sclk<=1;ldac_n<=1;state<=IDLE;
     end else case(state)
       IDLE: if(commit && !fault) begin
         snapshot<=codes;channel<=0;busy<=1;state<=LOAD;
       end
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
         if(channel==15) begin ldac_n<=0;ticks<=7;state<=LATCH;end
         else begin channel<=channel+1;state<=LOAD;end
       end else ticks<=ticks-1;
       LATCH: if(ticks==0) begin ldac_n<=1;done<=1;busy<=0;state<=IDLE;end else ticks<=ticks-1;
       default: begin state<=IDLE;fault<=1;busy<=0;cs_n<=1;sclk<=1;ldac_n<=1;end
     endcase
   end
 end
endmodule

// AD9910 profile 0 payload, 1 GHz *assumed configured* system clock.
// Exact floor(hz*2^32/1e9) via 32 successive remainder doublings.
// ready/valid transfers complete frames to a FUTURE Urukul CPLD transport.
module dds221(
 input wire clk,rst,permit,configured,start,
 input wire [31:0] hz,
 input wire [15:0] phase,amp,
 input wire [3:0] channel,
 input wire ready,
 output reg busy,valid,done,fault,
 output reg [71:0] frame,
 output reg [3:0] target
);
 reg [30:0] remn;
 reg [31:0] ftw;
 reg [5:0] n;
 reg [15:0] pow;
 reg [13:0] asf;
 wire [31:0] doubled={remn,1'b0};
 wire digit=doubled>=32'd1000000000;
 wire [31:0] nxt={ftw[30:0],digit};
 reg [15:0] wait_count;
 always @(posedge clk) begin
   if(rst) begin busy<=0;valid<=0;done<=0;fault<=0;frame<=0;target<=0;remn<=0;ftw<=0;n<=0;pow<=0;asf<=0;wait_count<=0;end
   else begin
     done<=0;
     if((busy&&(!permit||!configured||start)) || (start&&!busy&&(!permit||!configured||hz>=32'd400000000||channel>12))) begin
       fault<=1;busy<=0;valid<=0;
     end else if(start && !busy && !fault) begin
       busy<=1;valid<=0;remn<=hz[30:0];ftw<=0;n<=0;pow<=phase;asf<=amp[15:2];target<=channel;wait_count<=0;
     end else if(busy && !valid) begin
       remn<=digit ? doubled-32'd1000000000 : doubled;
       ftw<=nxt;n<=n+1;
       if(n==31) begin frame<={8'h0e,2'b00,asf,pow,nxt};valid<=1;end
     end else if(valid) begin
       if(ready) begin valid<=0;busy<=0;done<=1;end
       else if(wait_count==16'hffff) begin valid<=0;busy<=0;fault<=1;end
       else wait_count<=wait_count+1;
     end
   end
 end
endmodule

// Requires a level-translated, pulse-stretched input. Not raw SPAD pin.
module spad221(input wire clk,rst,input wire conditioned_async,output wire pulse);
 (* ASYNC_REG="TRUE" *) reg [1:0] sync;
 reg previous;
 always @(posedge clk) begin
   if(rst) begin sync<=0;previous<=0;end
   else begin sync<={sync[0],conditioned_async};previous<=sync[1];end
 end
 assign pulse=sync[1]&&!previous&&!rst;
endmodule

// Logical oven command only. External analog current regulator and independent
// watchdog/interlock are required; there is deliberately no PWM/power output.
module oven221(input wire clk,rst,permit,configured,request,
 input wire [15:0] code,input wire current_ok,temperature_ok,watchdog_ok,
 output wire command_enable,output wire [15:0] command_code);
 assign command_enable=!rst&&permit&&configured&&request&&current_ok&&temperature_ok&&watchdog_ok;
 assign command_code=command_enable?code:16'b0;
endmodule

// Logical adapter to V2.19 peripheral outputs. Explicit preload request is
// external to legacy RTIO; V2.19 firmware MUST NOT drive a physical board.
module adapter221(
 input wire clk,rst,permit,dc_configured,dds_configured,oven_configured,
 input wire dc_commit,input wire [767:0] dc_codes,
 input wire dds_start,input wire [3:0] dds_channel,input wire dds_ready,
 input wire [31:0] rf_freq_hz,input wire [383:0] dds_freq_hz,
 input wire [191:0] dds_phase,dds_amp,
 input wire rf_request,input wire [11:0] laser_request,
 input wire oven_request,input wire [15:0] oven_code,
 input wire current_ok,temperature_ok,watchdog_ok,
 input wire [31:0] monitor_sample,input wire monitor_valid,
 input wire conditioned_spad,
 output reg [31:0] rf_monitor,output wire spad_pulse,
 output wire dc_busy,dc_done,dc_fault,dc_cs_n,dc_sclk,dc_ldac_n,
 output wire [2:0] dc_sdi,
 output wire dds_busy,dds_valid,dds_done,dds_fault,
 output wire [71:0] dds_frame,output wire [3:0] dds_target,
 output wire oven_command_enable,output wire [15:0] oven_command_code,
 output wire rf_gate,output wire [11:0] laser_gate
);
 // Gate outputs held off at this stage: no acknowledgement of actual CPLD
 // / IO_UPDATE, initialization, calibration, or RF/laser safety qualification.
 assign rf_gate=1'b0;
 assign laser_gate=12'b0;
 wire [31:0] hz=dds_channel==12?rf_freq_hz:(dds_channel<12?dds_freq_hz[dds_channel*32+:32]:32'b0);
 wire [15:0] phase=dds_channel<12?dds_phase[dds_channel*16+:16]:16'b0;
 // RF amplitude currently requires an external calibrated setting; zero in test.
 wire [15:0] amp=dds_channel<12?dds_amp[dds_channel*16+:16]:16'b0;
 always @(posedge clk) if(rst) rf_monitor<=0;else if(monitor_valid) rf_monitor<=monitor_sample;
 dc221 dc(.clk(clk),.rst(rst),.permit(permit),.configured(dc_configured),.commit(dc_commit),.codes(dc_codes),
 .busy(dc_busy),.done(dc_done),.fault(dc_fault),.cs_n(dc_cs_n),.sclk(dc_sclk),.ldac_n(dc_ldac_n),.sdi(dc_sdi));
 dds221 dds(.clk(clk),.rst(rst),.permit(permit),.configured(dds_configured),.start(dds_start),.hz(hz),.phase(phase),.amp(amp),.channel(dds_channel),.ready(dds_ready),
 .busy(dds_busy),.valid(dds_valid),.done(dds_done),.fault(dds_fault),.frame(dds_frame),.target(dds_target));
 oven221 oven(.clk(clk),.rst(rst),.permit(permit),.configured(oven_configured),.request(oven_request),.code(oven_code),
 .current_ok(current_ok),.temperature_ok(temperature_ok),.watchdog_ok(watchdog_ok),.command_enable(oven_command_enable),.command_code(oven_command_code));
 spad221 spad(.clk(clk),.rst(rst),.conditioned_async(conditioned_spad),.pulse(spad_pulse));
endmodule
