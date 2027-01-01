`timescale 1ns/1ps
module test_bank;
reg clk=0;always #4 clk=~clk;
reg rst=1,wb_cyc=0,wb_stb=0,wb_we=0,interlock_async=1;
reg [3:0] wb_sel=15;reg [31:0] wb_adr=0, wb_dat_w=0;
wire [31:0] wb_dat_r,rf_freq_hz,rf_monitor;
wire wb_ack,wb_err,rf_enable,oven_enable,spad_gate,spad_pulse,dc_commit,spad_done;
wire [11:0] laser_mask;wire [15:0] oven_setpoint;wire [767:0] dc_codes;
wire [383:0] dds_freq_hz;wire [191:0] dds_phase,dds_amp;wire [3:0] ion_id;
neqxt_peripherals bank(.*);
reg dds_start=0;reg [3:0] dds_channel=0;reg conditioned_spad=0;
wire dc_busy,dc_done,dc_fault,dc_cs_n,dc_sclk,dc_ldac_n;
wire [2:0] dc_sdi;wire dds_busy,dds_valid,dds_done,dds_fault;
wire [71:0] dds_frame;wire [3:0] dds_target;wire oven_command_enable,rf_gate;
wire [15:0] oven_command_code;wire [11:0] laser_gate;
adapter221 adapter(.clk(clk),.rst(rst),.permit(interlock_async),.dc_configured(1'b1),.dds_configured(1'b1),.oven_configured(1'b1),
 .dc_commit(dc_commit),.dc_codes(dc_codes),.dds_start(dds_start),.dds_channel(dds_channel),.dds_ready(1'b1),
 .rf_freq_hz(rf_freq_hz),.dds_freq_hz(dds_freq_hz),.dds_phase(dds_phase),.dds_amp(dds_amp),
 .rf_request(rf_enable),.laser_request(laser_mask),.oven_request(oven_enable),.oven_code(oven_setpoint),
 .current_ok(1'b1),.temperature_ok(1'b1),.watchdog_ok(1'b1),.monitor_sample(32'habcd),.monitor_valid(1'b1),
 .conditioned_spad(conditioned_spad),.rf_monitor(rf_monitor),.spad_pulse(spad_pulse),
 .dc_busy(dc_busy),.dc_done(dc_done),.dc_fault(dc_fault),.dc_cs_n(dc_cs_n),.dc_sclk(dc_sclk),.dc_ldac_n(dc_ldac_n),.dc_sdi(dc_sdi),
 .dds_busy(dds_busy),.dds_valid(dds_valid),.dds_done(dds_done),.dds_fault(dds_fault),.dds_frame(dds_frame),.dds_target(dds_target),
 .oven_command_enable(oven_command_enable),.oven_command_code(oven_command_code),.rf_gate(rf_gate),.laser_gate(laser_gate));
task wr(input [31:0] a,d);begin
 @(negedge clk);wb_adr=a;wb_dat_w=d;wb_we=1;wb_stb=1;wb_cyc=1;
 #1;if(!wb_ack||wb_err)$fatal(1,"write reject %h",a);
 @(negedge clk);wb_cyc=0;wb_stb=0;wb_we=0;
end endtask
task rd(input [31:0] a,d);begin
 @(negedge clk);wb_adr=a;wb_we=0;wb_stb=1;wb_cyc=1;
 #1;if(!wb_ack||wb_err||wb_dat_r!==d)$fatal(1,"read %h expected %h got %h",a,d,wb_dat_r);
 @(negedge clk);wb_cyc=0;wb_stb=0;
end endtask
initial begin
 repeat(4)@(negedge clk);rst=0;repeat(5)@(negedge clk);
 wr('h0004,1);rd('h1008,'habcd);
 wr('h2100,1234);wr('h2000,1);wait(dc_done);@(negedge clk);
 rd('h2200,1234);if(dc_fault)$fatal(1,"DC fault");
 wr('h3100,70000000);wr('h3104,128);wr('h3108,1000);
 @(negedge clk);dds_start=1;@(negedge clk);dds_start=0;wait(dds_done);
 if(dds_frame!==72'h0e00fa008011eb851e)$fatal(1,"mapped DDS %h",dds_frame);
 wr('h4004,345);wr('h4000,1);if(!oven_command_enable||oven_command_code!=345)$fatal(1,"oven");
 wr('h5004,100);wr('h5008,3);wr('h5014,2);wr('h5000,1);
 repeat(3)begin @(negedge clk);conditioned_spad=1;repeat(4)@(negedge clk);conditioned_spad=0;repeat(4)@(negedge clk);end
 wait(spad_done);@(negedge clk);rd('h500c,3);rd('h5010,0);
 interlock_async=0;repeat(4)@(negedge clk);
 if(oven_command_enable||rf_gate||laser_gate)$fatal(1,"gate");
 $display("PASS existing Wishbone register bank -> DC, DDS, monitor, oven, SPAD (3 photons)");$finish;
end
initial begin #2000000;$fatal(1,"timeout bank");end
endmodule
