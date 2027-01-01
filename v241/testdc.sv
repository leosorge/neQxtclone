`timescale 1ns/1ps
module testdc241;
reg clk=0;always #4 clk=~clk;
reg rst=1,permit=1,dc_configured=1,preload=0,arm=0;
reg [767:0] codes=0;
reg [63:0] now_tick=0,commit_tick=0;
reg oven_configured=1,oven_request=1;
reg [3:0] ttl_in=0;
wire [3:0] ttl_out;wire [5:0] dc_eem_out;
wire busy,prepared,armed,done,fault,spad_pulse,oven_enable_candidate,rf_gate;
wire [11:0] laser_gate;
reg stage_write=0;reg [3:0] stage_row=0;reg [47:0] stage_data=0;
wire stage_ready;wire [15:0] stage_valid;wire cs_n,sclk,ldac_n;wire [2:0] sdi;
assign dc_eem_out={sdi,ldac_n,cs_n,sclk};
assign rf_gate=0;assign laser_gate=0;
dc241 dut(.clk(clk),.rst(rst),.permit(permit),.configured(dc_configured),.preload(preload),.arm(arm),.stage_write(stage_write),.stage_row(stage_row),.stage_data(stage_data),.stage_ready(stage_ready),.stage_valid(stage_valid),.now_tick(now_tick),.commit_tick(commit_tick),.busy(busy),.prepared(prepared),.armed(armed),.done(done),.fault(fault),.cs_n(cs_n),.sclk(sclk),.ldac_n(ldac_n),.sdi(sdi));
ttl222 ttl(.clk(clk),.rst(rst),.permit(permit),.oven_configured(oven_configured),.oven_request(oven_request),.ttl_in(ttl_in),.ttl_out(ttl_out),.spad_pulse(spad_pulse),.oven_enable_candidate(oven_enable_candidate));
always @(negedge clk) if(rst) now_tick<=0;else now_tick<=now_tick+1;
integer frames=0,n=0,pulses=0,i,k,latches=0;
reg [23:0] sh[0:2];reg check_frames=1;reg [63:0] latch_tick,begin_tick;

always @(posedge clk) if(spad_pulse)pulses=pulses+1;
always @(negedge sclk) if(!cs_n&&!rst&&check_frames)begin
 for(integer j=0;j<3;j=j+1)sh[j]={sh[j][22:0],dc_eem_out[3+j]};n=n+1;
end
always @(posedge cs_n) if(!rst&&check_frames) begin
 if(n!=24)$fatal(1,"SPI width %d",n);
 for(integer j=0;j<3;j=j+1)
  if(sh[j]!=={8'(16+frames),16'(1000+j*16+frames)})$fatal(1,"wrong word frame %d chip %d",frames,j);
 frames=frames+1;n=0;
end
always @(negedge ldac_n) if(!rst)begin
 if(frames!=16 && check_frames)$fatal(1,"incomplete preload");
 latch_tick=now_tick;latches=latches+1;
end
task tick;begin @(negedge clk);#1;end endtask
task check(input bit ok,input string msg);if(!ok)$fatal(1,"%s",msg);endtask
task reset_dut;begin rst=1;preload=0;arm=0;repeat(3)tick;rst=0;tick;for(integer j=0;j<16;j=j+1)begin stage_row=4'(j);stage_data={16'(1032+j),16'(1016+j),16'(1000+j)};stage_write=1;tick;end stage_write=0;tick;end endtask
task load_codes;begin preload=1;tick;preload=0;end endtask
initial begin
 reset_dut;for(i=0;i<48;i=i+1)codes[i*16+:16]=1000+i;
 begin_tick=now_tick;load_codes;codes=0;stage_write=1;stage_row=15;stage_data=0;check(!stage_ready,"freeze");tick;stage_write=0;wait(prepared);tick;
 check(frames==16&&!fault&&!busy&&ldac_n&&latches==0,"preload complete no update");
 $display("PASS preload: 48 words / 16 parallel frames; %0d ticks",now_tick-begin_tick);
 repeat(120)begin tick;check(ldac_n&&!fault&&!busy,"no early update");end
 commit_tick=now_tick+100;arm=1;tick;arm=0;check(armed,"commit armed");
 wait(done);tick;
 check(latches==1&&latch_tick==commit_tick&&!fault&&!prepared&&!armed,"LDAC exactly requested timestamp");
 $display("PASS timestamped LDAC: %0d == %0d; one pulse only",latch_tick,commit_tick);
 ttl_in=4'b1110;repeat(4)tick;check(oven_enable_candidate,"oven permit");
 repeat(5)begin ttl_in[0]=1;repeat(4)tick;ttl_in[0]=0;repeat(4)tick;check(oven_enable_candidate,"SPAD independent");end
 check(pulses==5,"photon count");
 for(k=1;k<4;k=k+1)begin ttl_in[k]=0;repeat(4)tick;check(!oven_enable_candidate,"oven trip");ttl_in[k]=1;repeat(4)tick;end
 check(ttl_out==0&&!rf_gate&&!laser_gate,"no physical actuation");
 $display("PASS shared TTL: 5 SPAD pulses, 3 independent interlocks, physical outputs inhibited");
 check_frames=0;
 load_codes;repeat(20)tick;arm=1;commit_tick=now_tick+100;tick;arm=0;
 check(fault&&!prepared&&!busy&&ldac_n,"early arm rejected");
 reset_dut;load_codes;wait(prepared);tick;arm=1;commit_tick=now_tick-1;tick;arm=0;
 check(fault&&ldac_n&&!armed,"late arm rejected");
 reset_dut;load_codes;wait(prepared);tick;commit_tick=now_tick+100;arm=1;tick;arm=0;permit=0;tick;
 check(fault&&!armed&&ldac_n&&!busy,"permit loss cancels commit");permit=1;
 reset_dut;load_codes;repeat(20)tick;load_codes;check(fault&&ldac_n,"overlap rejected");
 check(latches==1,"no spurious LDAC");
 $display("PASS early/late arm, interlock cancellation, overlap; no spurious LDAC");$finish;
end
initial begin #2000000;$fatal(1,"timeout");end
endmodule
