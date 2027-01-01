// Real V2.10 ARTIQ scheduler via rtio_mmio; external staged host image.
// One shared clock, nominal 125 MHz. No actual physical actuator enable.
module rtio241 #(parameter TICKS_US=125, HALF=16, LOCK_TRIES=100, RAM_STYLE="distributed")(
 input wire clk,rst,cyc,stb,we,input wire [31:0] addr,wdata,input wire [3:0] sel,
 output wire ack,err,output wire [31:0] rdata,
 input wire permit,dc_configured,dds_configured,sampler_configured,oven_configured,
 input wire [3:0] urukul_rev9,dds_miso,input wire [31:0] att_stage,
 output wire [3:0] init_ready,output wire [127:0] att_shadow,output wire [95:0] urukul_status,
 output wire maintenance_busy,maintenance_fault,output wire [2:0] sync_candidate,
 input wire [415:0] frequencies,input wire [207:0] phases,amplitudes,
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
 wire spad_pulse;reg oven_request;reg [11:0] mask;reg [27:0] window;reg [3:0] ion;
 wire issue=event_stb&&!reject;
 wire [3:0] idx=ed[3:0];
 wire [31:0] hz=idx<=12?frequencies[idx*32+:32]:32'b0;
 wire [15:0] ph=idx<=12?phases[idx*16+:16]:16'b0;
 wire [15:0] amp=idx<=12?amplitudes[idx*16+:16]:16'b0;
 wire [3:0] m_update,p_update;
 wire m_start,p_start,spi_done,spi_busy,m_ar;
 wire [1:0] m_board,p_board;wire [2:0] m_sel,p_sel;
 wire [6:0] m_len;wire [71:0] m_tx,p_tx,spi_rx;
 // Local, word-addressed DC RAM staging. High word commits one complete 48-bit row.
 reg [31:0] stage_low;reg low_valid;
 wire stage_ready;wire [15:0] stage_valid;
 wire local_sel=addr>=32'h9100&&addr<=32'h910c;
 wire local_legal=sel==15&&!rst&&
  ((we&&stage_ready&&((addr==32'h9100)||(addr==32'h9104&&low_valid&&wdata[31:20]==0)))||
   (!we&&(addr==32'h9108||addr==32'h910c)));
 wire local_ack=cyc&&stb&&local_sel&&local_legal;
 wire stage_write=local_ack&&we&&addr==32'h9104;
 wire remote_ack,remote_err;wire [31:0] remote_data;
 assign ack=local_sel?local_ack:remote_ack;
 assign err=local_sel?(cyc&&stb&&!rst&&!local_legal):remote_err;
 assign rdata=local_sel?(addr==32'h9108 ?{16'b0,stage_valid}:addr==32'h910c ?{30'b0,low_valid,stage_ready}:32'b0):remote_data;
 always @(posedge clk)if(rst)begin stage_low<=0;low_valid<=0;end
 else if(local_ack&&we)begin if(addr==32'h9100)begin stage_low<=wdata;low_valid<=1;end
 else low_valid<=0;end

 wire fully_ready=&init_ready;
 reg sync_enable;
 assign sync_candidate=permit&&dds_configured&&!maintenance_fault&&sync_enable&&fully_ready?{3{now[0]}}:3'b0;
 assign dds_update=m_update|p_update;
 spi241 #(.GAP(10*TICKS_US)) shared_spi(.clk(clk),.rst(rst),.permit(permit&&dds_configured&&!maintenance_fault&&!dds_fault),.start(m_start||p_start),.board(m_start?m_board:p_board),.select(m_start?m_sel:p_sel),.length(m_start?m_len:7'd72),.tx(m_start?m_tx:p_tx),.att_read(m_start&&m_ar),.half_ticks(m_start?8'(HALF):8'd8),.miso(dds_miso),.busy(spi_busy),.done(spi_done),.rx(spi_rx),.sclk(dds_sclk),.mosi(dds_mosi),.cs(dds_cs));
 assign faults={adc_fault,dds_fault|maintenance_fault,dc_fault};
 assign laser_gate=0;assign rf_gate=0;
 assign laser_candidate=permit&&dds_configured&&fully_ready&&!dds_fault&&!maintenance_fault&&!maintenance_busy?(mask&committed[11:0]):12'b0;
 always @* begin
 reject=1;
 if(permit) case(ea)
 32'h9000: reject=!dc_configured||dc_busy||dc_prepared||dc_armed||dc_fault||stage_valid!=16'hffff||low_valid||(local_ack&&we)||ed!=0;
 32'h9004: reject=!dc_configured||!dc_prepared||dc_armed||dc_fault||ed<2;
 32'h9010: reject=!dds_configured||!fully_ready||maintenance_busy||maintenance_fault||dds_busy||dds_fault||ed>12||hz>=400000000;
 32'h9014: reject=!dds_configured||!fully_ready||maintenance_busy||maintenance_fault||dds_busy||dds_fault||ed>3||
  !(|(pending&(ed==0?13'h1000:ed==1?13'h000f:ed==2?13'h00f0:13'h0f00)));
 32'h9018: reject=!dds_configured||!fully_ready||maintenance_busy||maintenance_fault||dds_fault||ed>4095||((ed[11:0]&~committed[11:0])!=0);
 32'h9020: reject=!sampler_configured||adc_busy||adc_fault||ed!=0;
 32'h9024: reject=!oven_configured||ed>1;
 32'h9028: reject=window!=0||ed[31:28]>11||ed[27:0]==0;
 32'h9030: reject=!dds_configured||maintenance_busy||maintenance_fault||dds_busy||dds_fault||ed>3||init_ready[ed[1:0]];
 32'h9034: reject=!dds_configured||maintenance_busy||maintenance_fault||dds_busy||dds_fault||ed>3||!init_ready[ed[1:0]]||mask!=0||(ed==0&&att_stage[31:8]!=0);
 32'h9038: reject=!dds_configured||maintenance_busy||maintenance_fault||dds_busy||dds_fault||ed>3||!init_ready[ed[1:0]];
 32'h903c: reject=!dds_configured||!fully_ready||maintenance_fault||dds_fault||ed>1;
 default: reject=1;
 endcase
 end
 // SPAD count is retained for host readback; InputCollector payload remains ion ID.
 always @(posedge clk) begin
 if(rst) begin oven_request<=0;mask<=0;window<=0;ion<=0;spad_count<=0;spad_result<=0;sync_enable<=0;end
 else begin
 spad_result<=0;
 if(!permit) begin oven_request<=0;mask<=0;window<=0;sync_enable<=0;end
 else begin
 if(!dds_configured||dds_fault||maintenance_fault) begin mask<=0;sync_enable<=0;end
 if(issue&&ea==32'h903c)sync_enable<=ed[0];
 if(!oven_configured) oven_request<=0;
 if(issue&&ea==32'h9018) mask<=ed[11:0];
 if(issue&&ea==32'h9024) oven_request<=ed[0];
 if(issue&&ea==32'h9028) begin window<=ed[27:0];ion<=ed[31:28];spad_count<=0;end
 else if(window!=0) begin
 window<=window-1;if(spad_pulse&&spad_count!=32'hffffffff) spad_count<=spad_count+1;
 if(window==1) spad_result<=1;
 end
 end end end
 rtio_mmio mm(.clk(clk),.rst(rst),.cyc(cyc&&!local_sel),.stb(stb&&!local_sel),.we(we),.addr(addr),.wdata(wdata),.sel(sel),.ack(remote_ack),.err(remote_err),.rdata(remote_data),
 .event_stb(event_stb),.event_addr(ea),.event_data(ed),.event_reject(reject),.spad_done(spad_result),.ion_id(ion),.now(now),.events(events),.last_event(),.errors(errors));
 dc241 #(.RAM_STYLE(RAM_STYLE)) dc(.clk(clk),.rst(rst),.permit(permit),.configured(dc_configured),.preload(issue&&ea==32'h9000),.arm(issue&&ea==32'h9004),.stage_write(stage_write),.stage_row(wdata[19:16]),.stage_data({wdata[15:0],stage_low}),.stage_ready(stage_ready),.stage_valid(stage_valid),.now_tick(now),.commit_tick(now+{32'b0,ed}),.busy(dc_busy),.prepared(dc_prepared),.armed(dc_armed),.done(dc_done),.fault(dc_fault),.cs_n(dc_cs_n),.sclk(dc_sclk),.ldac_n(dc_ldac_n),.sdi(dc_sdi));
 profile241 ur(.clk(clk),.rst(rst),.permit(permit),.configured(dds_configured&&fully_ready&&!maintenance_fault),.start(issue&&ea==32'h9010),.update(issue&&ea==32'h9014),.channel(idx),.update_board(ed[1:0]),.hz(hz),.phase(ph),.amp(amp),.busy(dds_busy),.fault(dds_fault),.spi_done(spi_done),.spi_start(p_start),.spi_board(p_board),.select(p_sel),.frame(p_tx),.io_update(p_update),.pending(pending),.committed(committed));
 maintain241 #(.TICKS_US(TICKS_US),.LOCK_TRIES(LOCK_TRIES)) maintenance(.clk(clk),.rst(rst),.permit(permit),.clock_qualified(dds_configured),.start_init(issue&&ea==32'h9030),.start_att(issue&&ea==32'h9034),.start_status(issue&&ea==32'h9038),.board_req(ed[1:0]),.rev9(urukul_rev9),.att_req(att_stage),.spi_done(spi_done),.rx(spi_rx),.spi_start(m_start),.spi_board(m_board),.tx(m_tx),.length(m_len),.select(m_sel),.ar(m_ar),.busy(maintenance_busy),.fault(maintenance_fault),.ready(init_ready),.att_shadow(att_shadow),.status(urukul_status),.update(m_update));
 sampler223 adc(.clk(clk),.rst(rst),.permit(permit),.configured(sampler_configured),.start(issue&&ea==32'h9020),.miso(adc_miso),.cnv(adc_cnv),.sclk(adc_sclk),.cs_n(adc_cs_n),.busy(adc_busy),.done(adc_done),.fault(adc_fault),.samples(samples));
 ttl222 ttl(.clk(clk),.rst(rst),.permit(permit),.oven_configured(oven_configured),.oven_request(oven_request),.ttl_in(ttl_in),.ttl_out(ttl_out),.spad_pulse(spad_pulse),.oven_enable_candidate(oven_candidate));
endmodule
