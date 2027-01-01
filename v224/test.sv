`timescale 1ns/1ps
// Independent SPI slave model with measured bit counts, register writes and status responses.
module test224;
reg clk=0;always #4 clk=~clk;
reg rst=1,cyc=0,stb=0,we=1;reg [31:0] addr=0,wdata=0;reg [3:0] sel=15;
reg permit=1,dc_configured=1,dds_configured=1,sampler_configured=1,oven_configured=1;
reg [3:0] urukul_rev9=4'b1010;reg [31:0] att_stage=0;
reg [767:0] dc_codes=0;reg [415:0] frequencies=0;reg [207:0] phases=0,amplitudes=0;
reg [3:0] ttl_in=14;wire adc_miso=0;
wire ack,err;wire [31:0] rdata,events,spad_count;wire spad_result;
wire [63:0] now;wire [7:0] errors;wire dc_cs_n,dc_sclk,dc_ldac_n;wire [2:0] dc_sdi;
wire [3:0] dds_sclk,dds_mosi,dds_update,ttl_out;wire [11:0] dds_cs,laser_candidate,laser_gate;
wire adc_cnv,adc_sclk,adc_cs_n,oven_candidate,rf_gate;
wire [127:0] samples,att_shadow;wire [95:0] urukul_status;
wire [12:0] pending,committed;wire [2:0] faults,sync_candidate;
wire [3:0] init_ready;wire maintenance_busy,maintenance_fault;
reg [3:0] dds_miso;
rtio224 #(.TICKS_US(1),.HALF(2),.LOCK_TRIES(3)) dut(.*);
integer board=0,selcode=0,nb=0,rdidx=0,n=0,profiles=0,verified=0,cfgframes=0,attframes=0,updates=0;
reg [71:0] rxword=0;
reg [31:0] atten[0:3];
reg [3:0] pll[0:3];
reg [3:0] cfr1_seen[0:3],cfr2_seen[0:3],pfd_seen[0:3],zero_seen[0:3];
reg suppress_lock=0,bad_aux=0,bad_rev=0,bad_att=0;
reg [23:0] statusword;
integer cfg_len;
always @* begin
 cfg_len=urukul_rev9[board]?52:24;
 statusword={1'b0,(bad_rev?7'd7:(urukul_rev9[board]?7'd9:7'd8)),4'b0,(suppress_lock?4'b0:pll[board]),8'b0};
 dds_miso=0;
 if(selcode==1 && rdidx>=cfg_len-24 && rdidx<cfg_len) dds_miso[board]=statusword[cfg_len-1-rdidx];
 if(selcode==2 && rdidx<32) dds_miso[board]=atten[board][31-rdidx] ^ (bad_att&&rdidx==0);
 // AUX_DAC address 0x83, lower byte 0x7f; known profile-zero read returns 0.
 if(selcode>=4 && rdidx>=32 && rdidx<40 && rxword>>(rdidx-8)==8'h83 && !bad_aux)
 dds_miso[board]=(rdidx!=32);
end
always @(dds_cs) if(!rst)begin
 if(dds_cs!=0)begin
 for(integer k=0;k<4;k=k+1)if(dds_cs[k*3+:3]!=0)begin board=k;selcode=dds_cs[k*3+:3];end
 nb=0;rdidx=0;rxword=0;
 end else if(nb!=0)begin
 if(selcode==1)begin
 if(nb!=cfg_len || rxword[3:0]!=0)$fatal(1,"CPLD width/switch");
 if(urukul_rev9[board]&&rxword[50:47]!=15)$fatal(1,"rev9 attenuator enable");
 if(urukul_rev9[board]?(rxword[19:8]!=0):(rxword[10:8]!=0))$fatal(1,"profile0 select");
 cfgframes=cfgframes+1;
 end else if(selcode==2) begin
 if(nb!=32&&nb!=64)$fatal(1,"ATT length");
 if(nb==64&&rxword[63:32]!=0)$fatal(1,"ATT read shift");
 atten[board]=rxword[31:0];attframes=attframes+1;
 end else if(selcode>=4) begin
 case(nb)
 40: case(rxword[39:32])
 0:begin if(rxword[31:0]!=2)$fatal(1,"CFR1");cfr1_seen[board][selcode-4]=1;end
 1:begin if(rxword[31:0]!=32'h01010020||!cfr1_seen[board][selcode-4])$fatal(1,"CFR2");cfr2_seen[board][selcode-4]=1;end
 2:begin
 if(!cfr2_seen[board][selcode-4])$fatal(1,"PLL before CFR2");
 if(rxword[31:0]==32'h0d3fc550)pfd_seen[board][selcode-4]=1;
 else if(rxword[31:0]==32'h0d3fc150&&pfd_seen[board][selcode-4])pll[board][selcode-4]=1;
 else $fatal(1,"CFR3");
 end
 8'h83: if(!cfr1_seen[board][selcode-4])$fatal(1,"AUX before CFR1");
 default:$fatal(1,"DDS opcode %h",rxword);
 endcase
 72:if(rxword[71:64]==8'h0e)begin
 if(rxword[63:0]==0)zero_seen[board][selcode-4]=1;
 else begin
 if(!(&init_ready)||rxword!==72'h0e1234abcd19999999)$fatal(1,"runtime profile");
 profiles=profiles+1;end
 end else if(rxword[71:64]==8'h8e&&zero_seen[board][selcode-4])verified=verified+1;
 else $fatal(1,"profile opcode");
 default:$fatal(1,"DDS length %d",nb);
 endcase
 end
 selcode=0;
 end end
always @(posedge dds_sclk[0] or posedge dds_sclk[1] or posedge dds_sclk[2] or posedge dds_sclk[3]) if(!rst)begin
 rxword={rxword[70:0],dds_mosi[board]};nb=nb+1;
end
always @(negedge dds_sclk[0] or negedge dds_sclk[1] or negedge dds_sclk[2] or negedge dds_sclk[3]) if(!rst&&dds_cs!=0)rdidx=rdidx+1;
always @(posedge dds_update[0] or posedge dds_update[1] or posedge dds_update[2] or posedge dds_update[3]) if(!rst)updates=updates+1;
always @(posedge clk) if(!rst&&(rf_gate||laser_gate!=0||ttl_out!=0))$fatal(1,"physical actuation");
task tick;begin @(negedge clk);#1;end endtask
task check(input bit ok,input string msg);if(!ok)$fatal(1,"%s",msg);endtask
task wr(input [31:0] a,d);begin addr=a;wdata=d;cyc=1;stb=1;#1;check(ack&&!err,"Wishbone");tick;cyc=0;stb=0;repeat(3)tick;end endtask
task queue(input [31:0] a,d);reg [63:0] ts;begin ts=now+256;wr('h8008,ts[31:0]);wr('h800c,ts[63:32]);wr('h8010,a);wr('h8014,d);wr('h8018,1);n=n+1;wait(events==n);tick;end endtask
task reset_all;begin
 rst=1;permit=1;nb=0;rdidx=0;selcode=0;n=0;
 for(integer k=0;k<4;k=k+1)begin atten[k]=32'hffffffff;pll[k]=0;cfr1_seen[k]=0;cfr2_seen[k]=0;pfd_seen[k]=0;zero_seen[k]=0;end
 repeat(5)tick;rst=0;tick;
end endtask
task init_board(input integer i);begin queue('h9030,i);wait(init_ready[i]||maintenance_fault);tick;check(init_ready[i]&&!maintenance_fault,"initialization");end endtask
initial begin
 reset_all;for(integer k=0;k<13;k=k+1)begin frequencies[k*32+:32]=100000000;phases[k*16+:16]=16'habcd;amplitudes[k*16+:16]=16'h48d0;end
 queue('h9010,0);check(errors[4]&&dds_cs==0,"reject uninitialised");
 reset_all;
 for(integer i=0;i<4;i=i+1)init_board(i);
 check(init_ready==15&&verified==16&&att_shadow==0&&!faults&&!errors,"all ready");
 $display("PASS both CPLD revisions, 16 DDS init/readback, PLL lock, zero profiles, maximum attenuation");
 att_stage=32'h10203040;queue('h9034,2);wait(!maintenance_busy);tick;
 check(att_shadow[95:64]==att_stage&&atten[2]==att_stage&&!faults,"attenuation restore");
 queue('h9038,2);wait(!maintenance_busy);tick;check(urukul_status[59:56]==15&&!faults,"status read");
 queue('h903c,1);repeat(4)begin tick;check(sync_candidate=={3{now[0]}},"sync common tick");end
 queue('h9010,5);wait(pending[5]);tick;queue('h9014,2);wait(committed[5]);tick;
 check(profiles==1&&!errors&&!faults,"RTIO runtime transfer");
 $display("PASS RTIO attenuator write/read/restore, status, SYNC candidate and operational DDS profile");
 permit=0;repeat(4)tick;check(init_ready==0&&maintenance_fault&&sync_candidate==0,"permit loss");
 // Fault tests independent of command source and accelerated timing.
 reset_all;bad_rev=1;queue('h9030,1);wait(maintenance_fault);check(!init_ready,"wrong revision");bad_rev=0;
 reset_all;bad_att=1;queue('h9030,0);wait(maintenance_fault);check(!init_ready,"wrong attenuation");bad_att=0;
 reset_all;bad_aux=1;queue('h9030,0);wait(maintenance_fault);check(!init_ready,"wrong AUX");bad_aux=0;
 reset_all;suppress_lock=1;queue('h9030,0);wait(maintenance_fault);check(!init_ready,"PLL timeout");suppress_lock=0;
 $display("PASS rejection: uninitialized, revision, attenuation, AUX, PLL timeout and permit loss");
 $finish;
end
initial begin #5000000;$fatal(1,"timeout");end
endmodule
