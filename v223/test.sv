`timescale 1ns/1ps
module test223;
reg clk=0;always #4 clk=~clk;
reg rst=1,cyc=0,stb=0,we=1;reg [31:0] addr=0,wdata=0;reg [3:0] sel=15;
reg permit=1,dc_configured=1,dds_configured=1,sampler_configured=1,oven_configured=1;
reg [767:0] dc_codes=0;reg [415:0] frequencies=0;reg [207:0] phases=0,amplitudes=0;
reg [3:0] ttl_in=14;wire adc_miso;
wire ack,err;wire [31:0] rdata,events,spad_count;wire spad_result;
wire [63:0] now;wire [7:0] errors;wire dc_cs_n,dc_sclk,dc_ldac_n;wire [2:0] dc_sdi;
wire [3:0] dds_sclk,dds_mosi,dds_update,ttl_out;wire [11:0] dds_cs,laser_candidate,laser_gate;
wire adc_cnv,adc_sclk,adc_cs_n,oven_candidate,rf_gate;
wire [127:0] samples;wire [12:0] pending,committed;wire [2:0] faults;
rtio223 dut(.*);
localparam [127:0] ADC=128'h8001_7777_0000_ffff_0123_4567_aaaa_5555;
integer ai=0,frames=0,bits=0,updates=0,n=0,b=0;reg [71:0] word72;
reg [63:0] dc_deadline,update_dispatch;integer ldacs=0;
assign adc_miso=ADC[127-ai];
always @(negedge adc_sclk) if(!adc_cs_n&&!rst&&ai<127) ai=ai+1;
always @(posedge clk) if(!rst&&dut.event_stb&&!dut.reject)begin
 if(dut.ea==32'h9004)dc_deadline=now+dut.ed;
 if(dut.ea==32'h9014)update_dispatch=now;
end
always @(negedge dc_ldac_n) if(!rst)begin
 if(dut.dc.deadline!==dc_deadline)$fatal(1,"LDAC deadline");
 if(now!=dc_deadline && now!=dc_deadline+1)$fatal(1,"LDAC edge timestamp now=%d expected=%d",now,dc_deadline);
 ldacs=ldacs+1;
end
always @(posedge dds_sclk[0] or posedge dds_sclk[1] or posedge dds_sclk[2] or posedge dds_sclk[3]) if(!rst)begin
 for(integer j=0;j<4;j=j+1) if(dds_sclk[j])begin b=j;word72={word72[70:0],dds_mosi[j]};bits=bits+1;end
end
always @(dds_cs) if(!rst&&dds_cs==0&&bits!=0)begin
 if(bits!=72||word72!==72'h0e1234abcd19999999)$fatal(1,"profile word=%h bits=%d",word72,bits);
 if(b!=(frames==0?1:frames==1?2:frames==2?3:0))$fatal(1,"board route %d",b);
 frames=frames+1;bits=0;
end
always @(posedge dds_update[0] or posedge dds_update[1] or posedge dds_update[2] or posedge dds_update[3]) if(!rst)begin
 if(now!=update_dispatch&&now!=update_dispatch+1)$fatal(1,"IO_UPDATE edge timing");updates=updates+1;end
task tick;begin @(negedge clk);#1;end endtask
task check(input bit ok,input string msg);if(!ok)$fatal(1,"%s",msg);endtask
task wr(input [31:0] a,d);begin addr=a;wdata=d;cyc=1;stb=1;#1;check(ack&&!err,"Wishbone write");tick;cyc=0;stb=0;repeat(3)tick;end endtask
task queue(input [31:0] a,d);reg [63:0] ts;begin ts=now+256;wr('h8008,ts[31:0]);wr('h800c,ts[63:32]);wr('h8010,a);wr('h8014,d);wr('h8018,1);n=n+1;wait(events==n);tick;end endtask
task profile(input integer ch,input integer board);begin
 queue('h9010,ch);wait(dds_cs!=0);
 check(dds_cs[board*3+:3]==(ch==12?4:4+ch%4),"encoded CS");
 wait(pending[ch]);tick;check(!committed[ch],"no early update");
 queue('h9014,board);wait(dds_update!=0);check(dds_update==(1<<board),"isolated update");
 wait(dds_update==0);tick;check(committed[ch]&&!pending[ch],"commit bookkeeping");
 end endtask
initial begin
 repeat(5)tick;rst=0;tick;
 for(integer k=0;k<13;k=k+1)begin frequencies[k*32+:32]=100000000;phases[k*16+:16]=16'habcd;amplitudes[k*16+:16]=16'h48d0;end
 profile(3,1);profile(5,2);profile(10,3);profile(12,0);
 check(frames==4&&updates==4&&!errors&&!faults,"four boards functional");
 $display("PASS 4 isolated Urukul profiles, 72-bit SPI, encoded CS and independent RTIO IO_UPDATE");
 queue('h9018,8);check(laser_candidate==8&&laser_gate==0&&!rf_gate,"candidate only");
 queue('h9000,0);wait(dut.dc_prepared);tick;queue('h9004,128);wait(ldacs==1);wait(dc_ldac_n);tick;
 $display("PASS RTIO DC preload and timestamped LDAC");
 queue('h9020,0);wait(dut.adc_done);tick;check(samples===ADC,"Sampler signed raw words");
 queue('h9024,1);check(oven_candidate&&!ttl_out,"oven candidate only");
 queue('h9028,32'h30000080);
 repeat(3)begin ttl_in[0]=1;repeat(5)tick;ttl_in[0]=0;repeat(5)tick;end
 wait(spad_result);tick;check(spad_count==3,"SPAD window count");
 wr('h802c,now[31:0]+128);wr('h8030,0);wr('h8034,1);repeat(30)tick;
 addr='h8038;#1;check(rdata==0,"InputCollector status");addr='h803c;#1;check(rdata==3,"InputCollector ion ID");
 $display("PASS 8 ADC words, SPAD count and real ARTIQ InputCollector, oven candidate");
 queue('h9014,1);check(errors[4],"empty update rejection sticky");
 permit=0;repeat(4)tick;check(!laser_candidate&&!oven_candidate&&!laser_gate&&!rf_gate&&!ttl_out,"permit off");
 $display("PASS rejection and actuator inhibition");$finish;
end
initial begin #2000000;$fatal(1,"timeout");end
endmodule
