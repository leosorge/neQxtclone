`timescale 1ns/1ps
module test;
reg clk=0; always #4 clk=~clk;
reg rst=1,permit=1,dc_configured=1,dds_configured=1,oven_configured=1;
reg dc_commit=0;reg [767:0] dc_codes=0;
reg dds_start=0;reg [3:0] dds_channel=0;reg dds_ready=0;
reg [31:0] rf_freq_hz=35000000;reg [383:0] dds_freq_hz=0;
reg [191:0] dds_phase=0,dds_amp=0;
reg rf_request=1;reg [11:0] laser_request=4095;
reg oven_request=1;reg [15:0] oven_code=16'h1234;
reg current_ok=1,temperature_ok=1,watchdog_ok=1;
reg [31:0] monitor_sample=0;reg monitor_valid=0,conditioned_spad=0;
wire [31:0] rf_monitor;wire spad_pulse,dc_busy,dc_done,dc_fault,dc_cs_n,dc_sclk,dc_ldac_n;
wire [2:0] dc_sdi;wire dds_busy,dds_valid,dds_done,dds_fault;
wire [71:0] dds_frame;wire [3:0] dds_target;
wire oven_command_enable;wire [15:0] oven_command_code;wire rf_gate;wire [11:0] laser_gate;
adapter221 dut(.*);
integer frames=0,n=0,pulses=0,i,j,cycle=0,start_cycle;
reg [23:0] sh[0:2];
always @(posedge clk) begin cycle=cycle+1;if(spad_pulse)pulses=pulses+1;end
always @(negedge dc_sclk) if(!dc_cs_n && !rst) begin
  for(integer k=0;k<3;k=k+1) sh[k]={sh[k][22:0],dc_sdi[k]};
  n=n+1;
end
reg check_frames=1;
always @(posedge dc_cs_n) if(!rst && check_frames) begin
  if(n!=24) $fatal(1,"SPI width %d",n);
  for(integer k=0;k<3;k=k+1)
    if(sh[k]!=={8'(16+frames),16'(1000+k*16+frames)}) $fatal(1,"bad frame channel %d chip %d: %h",frames,k,sh[k]);
  n=0;frames=frames+1;
end
always @(negedge dc_ldac_n) if(!rst && frames!=16) $fatal(1,"premature LDAC");
task tick; begin @(negedge clk);end endtask
task check(input bit ok,input string msg); if(!ok)$fatal(1,"%s",msg);endtask
task dds_test(input [3:0] ch,input [31:0] hz,input [15:0] ph,am);
 reg [63:0] expected_ftw;reg [71:0] exp_frame;
 begin
  if(ch<12) begin dds_freq_hz[ch*32+:32]=hz;dds_phase[ch*16+:16]=ph;dds_amp[ch*16+:16]=am;end
  else rf_freq_hz=hz;
  expected_ftw=(64'(hz)<<32)/1000000000;
  exp_frame={8'h0e,2'b0,am[15:2],ph,expected_ftw[31:0]};
  dds_channel=ch;dds_start=1;tick;dds_start=0;wait(dds_valid);tick;
  check(dds_frame==exp_frame && dds_target==ch,"DDS frame/FTW");
  repeat(4) begin tick;check(dds_valid && dds_frame==exp_frame,"backpressure");end
  dds_ready=1;tick;dds_ready=0;check(dds_done&&!dds_busy,"DDS acknowledgement");tick;
 end
endtask
initial begin
 repeat(3)tick;rst=0;tick;
 for(i=0;i<48;i=i+1)dc_codes[i*16+:16]=1000+i;
 start_cycle=cycle;dc_commit=1;tick;dc_commit=0;
 // Snapshotted frame must not change after transaction accepted.
 dc_codes=0;
 wait(dc_done);tick;
 check(frames==16&&!dc_fault&&!dc_busy,"all 48 DAC words");
 $display("PASS DC: 48 words, 16 parallel frames; %0d ticks",cycle-start_cycle);
 for(i=0;i<12;i=i+1)dds_test(i,70000000+i*20000, i*128,1000+i*10);
 dds_test(12,35000000,0,0);
 $display("PASS DDS: 13 channels; exact FTW and held valid");
 monitor_sample=32'h12345678;monitor_valid=1;tick;monitor_valid=0;
 check(rf_monitor==32'h12345678,"monitor");
 check(oven_command_enable&&oven_command_code==16'h1234,"oven command");
 temperature_ok=0;#1;check(!oven_command_enable&&oven_command_code==0,"oven trip");temperature_ok=1;
 repeat(5)begin conditioned_spad=1;repeat(4)tick;conditioned_spad=0;repeat(4)tick;end
 check(pulses==5,"SPAD conditioned pulse count");
 check(!rf_gate&&!laser_gate,"outputs stay inhibited");
 $display("PASS monitor, oven interlocks, SPAD 5/5, RF/laser inhibited");
 // Reject overlapping commit and block LDAC; only reset clears fault.
 check_frames=0;dc_commit=1;tick;dc_commit=0;repeat(20)tick;dc_commit=1;tick;dc_commit=0;
 check(dc_fault&&!dc_busy&&dc_cs_n&&dc_ldac_n,"overlap rejected");
 dds_channel=0;dds_freq_hz[31:0]=400000000;dds_start=1;tick;dds_start=0;
 check(dds_fault&&!dds_busy&&!dds_valid,"out-of-range DDS rejected");
 permit=0;#1;check(!oven_command_enable&&!rf_gate&&!laser_gate,"interlock");
 $display("PASS overlap, invalid DDS, interlock");$finish;
end
initial begin #2000000;$fatal(1,"timeout");end
endmodule
