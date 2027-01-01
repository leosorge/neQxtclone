// Logical SPI interfaces only; no physical EEM PHY or actuator enable.
module urukul223(
 input wire clk,rst,permit,configured,start,update,
 input wire [3:0] channel,input wire [1:0] update_board,
 input wire [31:0] hz,input wire [15:0] phase,amp,
 output wire busy,output reg fault,
 output reg [3:0] sclk,mosi,io_update,
 output reg [11:0] cs,
 output reg [12:0] pending,committed
);
 wire calc_busy,valid,calc_fault; wire [71:0] frame;wire [3:0] target;
 reg [71:0] sh;reg [6:0] bitnum;reg [3:0] ticks;reg [2:0] state;
 reg [1:0] board;reg [3:0] selected;
 wire [1:0] target_board=target==12?2'd0:(target<4?2'd1:(target<8?2'd2:2'd3));
 assign busy=calc_busy||state!=0;
 dds221 calc(.clk(clk),.rst(rst),.permit(permit),.configured(configured),.start(start&&!busy&&!fault),.hz(hz),.phase(phase),.amp(amp),.channel(channel),.ready(state==0&&!fault),.busy(calc_busy),.valid(valid),.done(),.fault(calc_fault),.frame(frame),.target(target));
 function [12:0] mask(input [1:0] b);
 case(b) 0:mask=13'h1000;1:mask=13'h000f;2:mask=13'h00f0;3:mask=13'h0f00;endcase
 endfunction
 always @(posedge clk) begin
 if(rst) begin fault<=0;sclk<=0;mosi<=0;cs<=0;io_update<=0;pending<=0;committed<=0;sh<=0;bitnum<=0;ticks<=0;state<=0;board<=0;selected<=0;end
 else if(calc_fault||(!permit||!configured)&&(busy||pending!=0||committed!=0||start||update)||
   (start&&(busy||update))||(update&&(busy||!(|(pending&mask(update_board)))))) begin
 fault<=1;state<=0;sclk<=0;mosi<=0;cs<=0;io_update<=0;pending<=0;committed<=0;
 end else if(!fault) case(state)
 0: if(valid) begin
 board<=target_board;selected<=target;sh<=frame;bitnum<=0;ticks<=7;
 cs[target_board*3+:3]<=3'd4+(target==12?2'd0:target[1:0]);mosi[target_board]<=frame[71];state<=1;
 end else if(update) begin
 io_update[update_board]<=1;ticks<=7;state<=4;
 committed<=committed|(pending&mask(update_board));pending<=pending&~mask(update_board);
 end
 1: if(ticks==0) begin sclk[board]<=1;ticks<=7;state<=2;end else ticks<=ticks-1;
 2: if(ticks==0) begin sclk[board]<=0;ticks<=7;
 if(bitnum==71) state<=3;else begin sh<=sh<<1;mosi[board]<=sh[70];bitnum<=bitnum+1;state<=1;end
 end else ticks<=ticks-1;
 3: if(ticks==0) begin cs<=0;mosi<=0;pending[selected]<=1;state<=0;end else ticks<=ticks-1;
 4: if(ticks==0) begin io_update<=0;state<=0;end else ticks<=ticks-1;
 default: begin state<=0;fault<=1;end
 endcase
 end
endmodule

// Sampler ADC logical ADC SPI: CNV high 32 ns, wait 480 ns, 128 serial bits.
// No PGIA configuration or calibration; qualified configured flag is external.
module sampler223(input wire clk,rst,permit,configured,start,miso,
 output reg cnv,sclk,cs_n,busy,done,fault,output reg [127:0] samples);
 reg [127:0] shift;reg [6:0] bitnum;reg [6:0] ticks;reg [2:0] state;
 always @(posedge clk) begin
 if(rst) begin cnv<=0;sclk<=0;cs_n<=1;busy<=0;done<=0;fault<=0;samples<=0;shift<=0;bitnum<=0;ticks<=0;state<=0;end
 else begin done<=0;
 if((busy||start)&&(!permit||!configured)||(start&&busy)) begin fault<=1;busy<=0;cnv<=0;sclk<=0;cs_n<=1;state<=0;end
 else if(!fault) case(state)
 0: if(start) begin busy<=1;cnv<=1;ticks<=3;state<=1;bitnum<=0;end
 1: if(ticks==0) begin cnv<=0;ticks<=59;state<=2;end else ticks<=ticks-1;
 2: if(ticks==0) begin cs_n<=0;ticks<=7;state<=3;end else ticks<=ticks-1;
 3: if(ticks==0) begin sclk<=1;shift<={shift[126:0],miso};ticks<=7;state<=4;end else ticks<=ticks-1;
 4: if(ticks==0) begin sclk<=0;ticks<=7;if(bitnum==127) state<=5;else begin bitnum<=bitnum+1;state<=3;end end else ticks<=ticks-1;
 5: if(ticks==0) begin cs_n<=1;samples<=shift;done<=1;busy<=0;state<=0;end else ticks<=ticks-1;
 default: begin fault<=1;state<=0;busy<=0;end
 endcase end end
endmodule
