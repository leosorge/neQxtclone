// Real V2.10 ARTIQ scheduler via rtio_mmio; external staged host image.
// One shared clock, nominal 125 MHz. No actual physical actuator enable.
module rtio223(
 input wire clk,rst,cyc,stb,we,input wire [31:0] addr,wdata,input wire [3:0] sel,
 output wire ack,err,output wire [31:0] rdata,
 input wire permit,dc_configured,dds_configured,sampler_configured,oven_configured,
 input wire [767:0] dc_codes,input wire [415:0] frequencies,input wire [207:0] phases,amplitudes,
 input wire [3:0] ttl_in,input wire adc_miso,
 output wire [63:0] now,output wire [7:0] errors,output wire [31:0] events,
 output wire dc_cs_n,dc_sclk,dc_ldac_n,output wire [2:0] dc_sdi,
 output wire [3:0] dds_sclk,dds_mosi,dds_update,output wire [11:0] dds_cs,
 output wire adc_cnv,adc_sclk,adc_cs_n,output wire [127:0] samples,
 output wire [3:0] ttl_out,output wire oven_candidate,output wire [11:0] laser_candidate,
 output wire [11:0] laser_gate,output wire rf_gate,
 output wire [12:0] pending,committed,output wire [2:0] faults,
 output reg [31:0] spad_count,output reg spad_result
);
 wire event_stb;wire [31:0] ea,ed;reg reject;
 wire dc_busy,dc_prepared,dc_armed,dc_done,dc_fault,dds_busy,dds_fault,adc_busy,adc_done,adc_fault;
 wire spad_pulse;reg oven_request;reg [11:0] mask;reg [31:0] window;reg [3:0] ion;
 wire issue=event_stb&&!reject;
 wire [3:0] idx=ed[3:0];
 wire [31:0] hz=idx<=12?frequencies[idx*32+:32]:32'b0;
 wire [15:0] ph=idx<=12?phases[idx*16+:16]:16'b0;
 wire [15:0] amp=idx<=12?amplitudes[idx*16+:16]:16'b0;
 assign faults={adc_fault,dds_fault,dc_fault};
 assign laser_gate=0;assign rf_gate=0;
 assign laser_candidate=permit&&dds_configured&&!dds_fault?(mask&committed[11:0]):12'b0;
 always @* begin
 reject=1;
 if(permit) case(ea)
 32'h9000: reject=!dc_configured||dc_busy||dc_prepared||dc_armed||dc_fault||ed!=0;
 32'h9004: reject=!dc_configured||!dc_prepared||dc_armed||dc_fault||ed<2;
 32'h9010: reject=!dds_configured||dds_busy||dds_fault||ed>12||hz>=400000000;
 32'h9014: reject=!dds_configured||dds_busy||dds_fault||ed>3||
  !(|(pending&(ed==0?13'h1000:ed==1?13'h000f:ed==2?13'h00f0:13'h0f00)));
 32'h9018: reject=!dds_configured||dds_fault||ed>4095||((ed[11:0]&~committed[11:0])!=0);
 32'h9020: reject=!sampler_configured||adc_busy||adc_fault||ed!=0;
 32'h9024: reject=!oven_configured||ed>1;
 32'h9028: reject=window!=0||ed[31:28]>11||ed[27:0]==0;
 default: reject=1;
 endcase
 end
 // SPAD count is retained for host readback; InputCollector payload remains ion ID.
 always @(posedge clk) begin
 if(rst) begin oven_request<=0;mask<=0;window<=0;ion<=0;spad_count<=0;spad_result<=0;end
 else begin
 spad_result<=0;
 if(!permit) begin oven_request<=0;mask<=0;window<=0;end
 else begin
 if(!dds_configured||dds_fault) mask<=0;
 if(!oven_configured) oven_request<=0;
 if(issue&&ea==32'h9018) mask<=ed[11:0];
 if(issue&&ea==32'h9024) oven_request<=ed[0];
 if(issue&&ea==32'h9028) begin window<={4'b0,ed[27:0]};ion<=ed[31:28];spad_count<=0;end
 else if(window!=0) begin
 window<=window-1;if(spad_pulse&&spad_count!=32'hffffffff) spad_count<=spad_count+1;
 if(window==1) spad_result<=1;
 end
 end end end
 rtio_mmio mm(.clk(clk),.rst(rst),.cyc(cyc),.stb(stb),.we(we),.addr(addr),.wdata(wdata),.sel(sel),.ack(ack),.err(err),.rdata(rdata),
 .event_stb(event_stb),.event_addr(ea),.event_data(ed),.event_reject(reject),.spad_done(spad_result),.ion_id(ion),.now(now),.events(events),.last_event(),.errors(errors));
 dc222 dc(.clk(clk),.rst(rst),.permit(permit),.configured(dc_configured),.preload(issue&&ea==32'h9000),.arm(issue&&ea==32'h9004),.codes(dc_codes),.now_tick(now),.commit_tick(now+{32'b0,ed}),.busy(dc_busy),.prepared(dc_prepared),.armed(dc_armed),.done(dc_done),.fault(dc_fault),.cs_n(dc_cs_n),.sclk(dc_sclk),.ldac_n(dc_ldac_n),.sdi(dc_sdi));
 urukul223 ur(.clk(clk),.rst(rst),.permit(permit),.configured(dds_configured),.start(issue&&ea==32'h9010),.update(issue&&ea==32'h9014),.channel(idx),.update_board(ed[1:0]),.hz(hz),.phase(ph),.amp(amp),.busy(dds_busy),.fault(dds_fault),.sclk(dds_sclk),.mosi(dds_mosi),.io_update(dds_update),.cs(dds_cs),.pending(pending),.committed(committed));
 sampler223 adc(.clk(clk),.rst(rst),.permit(permit),.configured(sampler_configured),.start(issue&&ea==32'h9020),.miso(adc_miso),.cnv(adc_cnv),.sclk(adc_sclk),.cs_n(adc_cs_n),.busy(adc_busy),.done(adc_done),.fault(adc_fault),.samples(samples));
 ttl222 ttl(.clk(clk),.rst(rst),.permit(permit),.oven_configured(oven_configured),.oven_request(oven_request),.ttl_in(ttl_in),.ttl_out(ttl_out),.spad_pulse(spad_pulse),.oven_enable_candidate(oven_candidate));
endmodule
