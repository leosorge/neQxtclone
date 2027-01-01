// V2.24 logical maintenance controller, NOT a qualified physical PHY.
// Known configuration only: onboard 100 MHz XO, default divide by 4, PLL x40.
// Clock and protocol are externally identified before use. RF switches always off.
module spi224 #(parameter HALF=16, GAP=1250)(
 input wire clk,rst,permit,start,input wire [1:0] board,input wire [2:0] select,
 input wire [6:0] length,input wire [71:0] tx,input wire att_read,
 input wire [3:0] miso,
 output reg busy,done,output reg [71:0] rx,
 output reg [3:0] sclk,mosi,output reg [11:0] cs
);
 reg [71:0] sh;reg [6:0] n,len;reg [1:0] b;
 reg [31:0] delay_count;reg [2:0] state;reg ar;
 always @(posedge clk) begin
 if(rst||!permit) begin busy<=0;done<=0;rx<=0;sclk<=0;mosi<=0;cs<=0;state<=0;sh<=0;n<=0;len<=0;b<=0;delay_count<=0;ar<=0;end
 else begin done<=0;
 case(state)
 0: if(start) begin busy<=1;rx<=0;sh<=tx;mosi[board]<=tx[71];cs[board*3+:3]<=select;b<=board;len<=length;n<=0;ar<=att_read;delay_count<=HALF-1;state<=1;end
 1: if(delay_count==0) begin sclk[b]<=1;rx<={rx[70:0],miso[b]};delay_count<=HALF-1;state<=2;end else delay_count<=delay_count-1;
 2: if(delay_count==0) begin sclk[b]<=0;delay_count<=HALF-1;
   if(n==len-1) state<=3;
   else begin sh<=sh<<1;mosi[b]<=sh[70];n<=n+1;state<=1;if(ar&&n==31)delay_count<=GAP-1;end
 end else delay_count<=delay_count-1;
 3: if(delay_count==0) begin cs<=0;mosi<=0;state<=0;busy<=0;done<=1;end else delay_count<=delay_count-1;
 default: state<=0;
 endcase end end
endmodule

module maintain224 #(parameter TICKS_US=125, HALF=16, LOCK_TRIES=100)(
 input wire clk,rst,permit,clock_qualified,start_init,start_att,start_status,
 input wire [1:0] board_req,input wire [3:0] rev9,
 input wire [31:0] att_req,input wire [3:0] miso,
 output wire busy,output reg fault,output reg [3:0] ready,
 output reg [127:0] att_shadow,output reg [95:0] status,
 output wire [3:0] sclk,mosi,output reg [3:0] update,
 output wire [11:0] cs
);
 localparam [31:0] CFR3=32'h0d3fc150; // 0x0807c000 | VCO5<<24 | CP7<<19 | PLL_EN<<8 | 40<<1
 localparam IDLE=0,LAUNCH=1,WAIT_SPI=2,DELAY=3,PULSE=4,ADVANCE=5;
 reg [2:0] state;reg [5:0] step;reg [1:0] board,ch;
 reg is9,att_only,status_only;reg [31:0] att_target,timer;reg [7:0] attempts;
 reg [7:0] fail_code;
 wire [51:0] base_cfg=is9?52'h7800000000000:52'h0; // Rev9 all attenuators enabled, profile 0, RF off
 wire [51:0] cfg_reset=base_cfg|(is9?52'h0080000000000:52'h0000000100000);
 wire [6:0] cfg_len=is9?7'd52:7'd24;
 reg [71:0] tx;reg [6:0] length;reg [2:0] select;reg ar;
 wire [71:0] rx;wire spi_busy,spi_done;
 wire [2:0] ddscs=3'd4+{1'b0,ch};
 assign busy=state!=IDLE;
 spi224 #(.HALF(HALF),.GAP(10*TICKS_US)) spi(.clk(clk),.rst(rst),.permit(permit&&clock_qualified&&!fault),.start(state==LAUNCH),.board(board),.select(select),.length(length),.tx(tx),.att_read(ar),.miso(miso),.busy(spi_busy),.done(spi_done),.rx(rx),.sclk(sclk),.mosi(mosi),.cs(cs));
 function [71:0] cfgframe(input [51:0] c,input bit v);
  cfgframe=v?{c,20'b0}:{c[23:0],48'b0};
 endfunction
 always @* begin
 tx=0;length=40;select=ddscs;ar=0;
 case(step)
 0: begin select=1;length=cfg_len;tx=cfgframe(cfg_reset,is9);end
 1,11,16: begin select=1;length=cfg_len;tx=cfgframe(base_cfg,is9);end
 2: begin select=2;length=32;tx={att_target,40'b0};end
 3: begin select=2;length=64;tx={32'b0,att_target,8'b0};ar=1;end
 4: tx={8'h00,32'h00000002,32'b0};
 5: tx={8'h83,64'b0};
 6: tx={8'h01,32'h01010020,32'b0};
 7: tx={8'h02,(CFR3|32'h400),32'b0};
 8: tx={8'h02,CFR3,32'b0};
 12: begin length=72;tx={8'h0e,64'b0};end
 13: begin length=72;tx={8'h8e,64'b0};end
 default: ;
 endcase end
 task fail(input [7:0] reason);begin fault<=1;fail_code<=reason;ready<=0;state<=IDLE;update<=0;end endtask
 task pause_for(input [31:0] ticks);begin timer<=ticks-1;state<=DELAY;end endtask
 task pulse_for(input [31:0] ticks);begin timer<=ticks-1;update[board]<=1;state<=PULSE;end endtask
 always @(posedge clk) begin
 if(rst) begin state<=IDLE;step<=0;board<=0;ch<=0;is9<=0;att_only<=0;status_only<=0;att_target<=0;timer<=0;attempts<=0;fault<=0;ready<=0;att_shadow<=0;status<=0;update<=0;fail_code<=0;end
 else if(!fault) begin
 if((!permit||!clock_qualified)&&(busy||ready!=0||start_init||start_att||start_status))fail(1);
 else case(state)
 IDLE: if(start_init||start_att||start_status)begin
 board<=board_req;is9<=rev9[board_req];att_only<=start_att;status_only<=start_status;ch<=0;attempts<=0;
 if(start_init) begin ready[board_req]<=0;att_target<=0;step<=0;state<=LAUNCH;end
 else if(!ready[board_req])fail(2);
 else if(start_att)begin att_target<=att_req;step<=2;state<=LAUNCH;end
 else begin step<=16;state<=LAUNCH;end
 end
 LAUNCH: state<=WAIT_SPI;
 WAIT_SPI: if(spi_done)case(step)
 0: begin status[board*24+:24]<=rx[23:0];
 if(rx[22:16]!=(is9?7'd9:7'd8)||rx[3:0]!=0)fail(3);else pause_for(100*TICKS_US);end
 1: pause_for(1000*TICKS_US);
 2: state<=ADVANCE;
 3: if(rx[63:32]!=att_target)fail(4);else begin att_shadow[board*32+:32]<=att_target;if(att_only)state<=IDLE;else state<=ADVANCE;end
 4: pulse_for(1000*TICKS_US);
 5: if(rx[7:0]!=8'h7f)fail(5);else pause_for(50*TICKS_US);
 6: pulse_for(1000*TICKS_US);
 7: pulse_for(TICKS_US);
 8: pulse_for(1000*TICKS_US);
 11: begin status[board*24+:24]<=rx[23:0];
 if(rx[22:16]!=(is9?7'd9:7'd8)||rx[3:0]!=0)fail(3);
 else if(rx[8+ch])begin step<=12;state<=LAUNCH;end
 else if(attempts==LOCK_TRIES-1)fail(6);
 else begin attempts<=attempts+1;timer<=1000*TICKS_US-1;state<=DELAY;end end
 12: pulse_for(TICKS_US);
 13: if(rx[63:0]!=0)fail(7);else if(ch==3)begin ready[board]<=1;state<=IDLE;end
 else begin ch<=ch+1;attempts<=0;step<=4;state<=LAUNCH;end
 16: begin status[board*24+:24]<=rx[23:0];if(rx[22:16]!=(is9?7'd9:7'd8)||rx[3:0]!=0||rx[11:8]!=4'hf)fail(8);else state<=IDLE;end
 default: fail(9);
 endcase
 PULSE: if(timer==0)begin update<=0;if(step==4)pause_for(1000*TICKS_US);else state<=ADVANCE;end else timer<=timer-1;
 DELAY: if(timer==0)begin if(step==11)state<=LAUNCH;else state<=ADVANCE;end else timer<=timer-1;
 ADVANCE: begin step<=step==8?6'd11:step+1;state<=LAUNCH;end
 default: fail(10);
 endcase end end
endmodule
