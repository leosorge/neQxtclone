// V2.14 8N1 asynchronous serial link, nominal 125 MHz / 115200 baud.
// 32-byte RX FIFO, single-byte TX shifter, polling MMIO. No physical pin assignment.
module neqxt_uart #(
    parameter integer CLOCK_HZ=125000000, BAUD=115200,
    parameter integer DIV=(CLOCK_HZ+BAUD/2)/BAUD
)(
    input logic clk,rst,cyc,stb,we,
    input logic [31:0] addr,wdata,
    input logic [3:0] sel,
    input logic uart_rx,
    output wire uart_tx,
    output wire ack,err,
    output logic [31:0] rdata,
    output logic framing_error,rx_overflow
);
    localparam integer CW=$clog2(DIV);
    localparam logic [CW-1:0] FULL=CW'(DIV-1), HALF=CW'(DIV/2-1);
    (* ASYNC_REG="TRUE" *) logic [1:0] rx_sync;
    logic [CW-1:0] tx_timer,rx_timer;
    logic [9:0] tx_shift;
    logic [3:0] tx_left;
    logic [1:0] rx_state; // 0 idle, 1 confirm start, 2 data, 3 stop
    logic [2:0] rx_bit;
    logic [7:0] rx_shift;
    logic [7:0] fifo[0:31];
    logic [4:0] wr_ptr,rd_ptr;
    logic [5:0] count;
    logic legal;
    wire rx_ready=count!=0;
    wire tx_ready=tx_left==0;
    wire pop=ack&&!we&&addr==32'h9004&&rx_ready;
    wire frame=rx_state==3&&rx_timer==0&&rx_sync[1];
    wire push=frame&&(count<32||pop);
    assign uart_tx=tx_ready?1'b1:tx_shift[0];
    always_comb begin
        legal=1;rdata=0;
        case(addr)
          32'h9000: begin legal=!we;rdata={28'b0,rx_overflow,framing_error,tx_ready,rx_ready};end
          32'h9004: begin legal=!we;rdata=rx_ready?{24'b0,fifo[rd_ptr]}:0;end
          32'h9008: legal=we&&tx_ready&&wdata<=255;
          32'h900c: legal=we&&wdata==1; // clear UART flags only
          default:legal=0;
        endcase
    end
    assign ack=cyc&&stb&&sel==4'hf&&legal&&!rst;
    assign err=cyc&&stb&&(!legal||sel!=4'hf)&&!rst;
    always_ff @(posedge clk) begin
        if(rst)rx_sync<=2'b11;
        else rx_sync<={rx_sync[0],uart_rx};
    end
    always_ff @(posedge clk) begin
        if(rst)begin tx_shift<=10'h3ff;tx_timer<=0;tx_left<=0;end
        else if(ack&&we&&addr==32'h9008)begin
            tx_shift<={1'b1,wdata[7:0],1'b0};tx_timer<=FULL;tx_left<=10;
        end else if(!tx_ready)begin
            if(tx_timer==0)begin tx_shift<={1'b1,tx_shift[9:1]};tx_timer<=FULL;tx_left<=tx_left-1'b1;end
            else tx_timer<=tx_timer-1'b1;
        end
    end
    always_ff @(posedge clk) begin
        if(rst)begin
            rx_state<=0;rx_timer<=0;rx_bit<=0;rx_shift<=0;
            rd_ptr<=0;wr_ptr<=0;count<=0;framing_error<=0;rx_overflow<=0;
        end else begin
            if(ack&&we&&addr==32'h900c)begin framing_error<=0;rx_overflow<=0;end
            if(pop)rd_ptr<=rd_ptr+1'b1;
            if(push)begin fifo[wr_ptr]<=rx_shift;wr_ptr<=wr_ptr+1'b1;end
            case({push,pop})
             2'b10:count<=count+1'b1;
             2'b01:count<=count-1'b1;
             default:;
            endcase
            if(frame&&!push)rx_overflow<=1;
            if(rx_state==0)begin
                if(!rx_sync[1])begin rx_state<=1;rx_timer<=HALF;end
            end else if(rx_timer!=0)rx_timer<=rx_timer-1'b1;
            else case(rx_state)
              1:begin // reject false start
                  if(rx_sync[1])rx_state<=0;
                  else begin rx_state<=2;rx_bit<=0;rx_timer<=FULL;end
              end
              2:begin
                  rx_shift[rx_bit]<=rx_sync[1];rx_timer<=FULL;
                  if(rx_bit==7)rx_state<=3;else rx_bit<=rx_bit+1'b1;
              end
              3:begin if(!rx_sync[1])framing_error<=1;rx_state<=0;end
              default:rx_state<=0;
            endcase
        end
    end
endmodule
