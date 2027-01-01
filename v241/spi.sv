// One shared logical SPI engine; one duplex shift register replaces separate TX/RX.
module spi241 #(parameter GAP=1250)(
 input wire clk,rst,permit,start,input wire [1:0] board,input wire [2:0] select,
 input wire [6:0] length,input wire [71:0] tx,input wire att_read,input wire [7:0] half_ticks,
 input wire [3:0] miso,
 output reg busy,done,output wire [71:0] rx,
 output reg [3:0] sclk,mosi,output reg [11:0] cs
);
 reg [71:0] sh;reg [6:0] n,len;reg [1:0] b;reg [7:0] half_saved;
 reg [$clog2((GAP>256?GAP:256)+1)-1:0] delay_count;reg [2:0] state;reg ar;
 assign rx=sh;
 always @(posedge clk) begin
 if(rst||!permit) begin busy<=0;done<=0;sclk<=0;mosi<=0;cs<=0;state<=0;sh<=0;n<=0;len<=0;b<=0;half_saved<=0;delay_count<=0;ar<=0;end
 else begin done<=0;
 case(state)
 0: if(start) begin busy<=1;sh<=tx;mosi[board]<=tx[71];cs[board*3+:3]<=select;b<=board;len<=length;n<=0;ar<=att_read;half_saved<=half_ticks;delay_count<={24'b0,half_ticks}-1;state<=1;end
 1: if(delay_count==0) begin sclk[b]<=1;sh<={sh[70:0],miso[b]};delay_count<={24'b0,half_saved}-1;state<=2;end else delay_count<=delay_count-1;
 2: if(delay_count==0) begin sclk[b]<=0;delay_count<={24'b0,half_saved}-1;
   if(n==len-1) state<=3;
   else begin mosi[b]<=sh[71];n<=n+1;state<=1;if(ar&&n==31)delay_count<=GAP-1;end
 end else delay_count<=delay_count-1;
 3: if(delay_count==0) begin cs<=0;mosi<=0;state<=0;busy<=0;done<=1;end else delay_count<=delay_count-1;
 default: state<=0;
 endcase end end
endmodule

// V2.23 profile math, shared serializer. IO_UPDATE is still timestamped and board-specific.
module profile241(
 input wire clk,rst,permit,configured,start,update,
 input wire [3:0] channel,input wire [1:0] update_board,
 input wire [31:0] hz,input wire [15:0] phase,amp,input wire spi_done,
 output wire busy,output reg fault,output wire spi_start,output wire [1:0] spi_board,
 output wire [2:0] select,output wire [71:0] frame,
 output reg [3:0] io_update,output reg [12:0] pending,committed
);
 wire calc_busy,valid,calc_fault;wire [3:0] target;
 reg [1:0] state;reg [3:0] selected;reg [3:0] ticks;
 assign spi_board=target==12?2'd0:(target<4?2'd1:(target<8?2'd2:2'd3));
 assign select=3'd4+{1'b0,(target==12?2'd0:target[1:0])};
 assign busy=calc_busy||state!=0;
 assign spi_start=valid&&state==0&&!fault&&permit&&configured;
 dds221 calc(.clk(clk),.rst(rst),.permit(permit),.configured(configured),.start(start&&!busy&&!fault),.hz(hz),.phase(phase),.amp(amp),.channel(channel),.ready(spi_start),.busy(calc_busy),.valid(valid),.done(),.fault(calc_fault),.frame(frame),.target(target));
 function [12:0] mask(input [1:0] b);
 case(b) 0:mask=13'h1000;1:mask=13'h000f;2:mask=13'h00f0;3:mask=13'h0f00;endcase
 endfunction
 always @(posedge clk)begin
 if(rst)begin state<=0;selected<=0;ticks<=0;fault<=0;io_update<=0;pending<=0;committed<=0;end
 else if(calc_fault||(!permit||!configured)&&(busy||pending!=0||committed!=0||start||update)||
 (start&&(busy||update))||(update&&(busy||!(|(pending&mask(update_board))))))begin
 fault<=1;state<=0;io_update<=0;pending<=0;committed<=0;
 end else if(!fault)case(state)
 0:if(spi_start)begin selected<=target;state<=1;end
 else if(update)begin io_update[update_board]<=1;ticks<=7;state<=2;
 committed<=committed|(pending&mask(update_board));pending<=pending&~mask(update_board);end
 1:if(spi_done)begin pending[selected]<=1;state<=0;end
 2:if(ticks==0)begin io_update<=0;state<=0;end else ticks<=ticks-1;
 default:begin fault<=1;state<=0;end
 endcase end
endmodule
