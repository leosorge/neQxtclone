`timescale 1ns/1ps
module tb_peripherals;
    reg clk=0; always #4 clk=~clk; // 125 MHz
    reg rst=1, cyc=0, stb=0, we=0;
    reg [3:0] sel=15;
    reg [31:0] adr=0, din=0;
    wire [31:0] dout;
    wire ack, err;
    reg interlock=1, pulse=0;
    wire rf, oven, gate, commit, done;
    wire [11:0] laser;
    wire [31:0] rf_freq;
    wire [15:0] oven_set;
    wire [767:0] dc;
    wire [383:0] freq;
    wire [191:0] phase, amp;
    wire [3:0] ion;
    integer checks=0, transactions=0, j, k;
    reg [11:0] pattern=12'b011010010110;
    reg [31:0] out;
    neqxt_peripherals dut(
        .clk(clk),.rst(rst),.wb_cyc(cyc),.wb_stb(stb),.wb_we(we),
        .wb_sel(sel),.wb_adr(adr),.wb_dat_w(din),.wb_dat_r(dout),
        .wb_ack(ack),.wb_err(err),.interlock_async(interlock),
        .rf_monitor(32'h12345678),.spad_pulse(pulse),.rf_enable(rf),
        .oven_enable(oven),.spad_gate(gate),.laser_mask(laser),.rf_freq_hz(rf_freq),
        .oven_setpoint(oven_set),.dc_codes(dc),.dc_commit(commit),.dds_freq_hz(freq),
        .dds_phase(phase),.dds_amp(amp),.ion_id(ion),.spad_done(done));
    task check(input logic condition, input string label);
        begin
            checks=checks+1;
            if(condition !== 1'b1) $fatal(1,"FAIL %s @%0t",label,$time);
        end
    endtask
    task access(input bit wr, input [31:0] address, value, input [3:0] lanes,
                input bit expect_err, output reg [31:0] result);
        begin
            @(negedge clk); adr=address; din=value; sel=lanes; we=wr; cyc=1; stb=1;
            #1;
            check((ack===!expect_err)&&(err===expect_err),"ACK/ERR");
            result=dout; transactions=transactions+1;
            @(posedge clk); #1; cyc=0; stb=0;
        end
    endtask
    task w(input [31:0] a,v);
        access(1,a,v,15,0,out);
    endtask
    task r(input [31:0] a,v);
        begin access(0,a,0,15,0,out); check(out===v,$sformatf("read %h expected %h got %h",a,v,out)); end
    endtask
    task bad(input bit wr,input [31:0] a,v);
        access(wr,a,v,15,1,out);
    endtask
    initial begin
        repeat(3) @(posedge clk); @(negedge clk); rst=0;
        repeat(4) @(posedge clk); #1;
        check(!ack&&!err&&!rf&&!oven&&!gate&&laser==0,"reset/idle");
        r('h0,'h270); r('h4,0); r('h8,1); r('hc,0);
        r('h1004,35000000); r('h1008,'h12345678);
        r('h5004,250000); r('h5008,5); r('h5018,0);
        bad(0,'h9000,0); bad(0,'h10000000,0); bad(1,'h1001,1);
        bad(1,'h0,1); bad(0,'h2000,0); bad(1,'h2004,1);
        access(1,'h1004,123,4'b0011,1,out); r('h1004,35000000);
        bad(1,'h1000,1); bad(1,'h3000,1); bad(1,'h4000,1); bad(1,'h5000,1);
        bad(1,'h2000,1); bad(1,'h4,2);
        w('h4,1); w('h1000,1); check(rf,"RF enable");
        w('h1004,36000000); check(rf_freq==36000000,"RF setpoint output");
        for(j=0;j<48;j=j+1) begin
            r('h2100+4*j,32768); r('h2200+4*j,32768);
            w('h2100+4*j,j*100); check(dc[j*16+:16]==32768,"staging isolation");
        end
        bad(1,'h2100,65536); bad(1,'h2200,7); bad(0,'h21c0,0);
        w('h2000,1); check(commit,"commit strobe");
        r('h2004,1); check(!commit,"one-cycle strobe");
        for(j=0;j<48;j=j+1) begin
            r('h2200+4*j,j*100); check(dc[j*16+:16]==j*100,"DC output");
        end
        w('h3000,4095); check(laser==4095,"12 laser requests");
        bad(1,'h3000,4096); r('h3000,4095);
        for(j=0;j<12;j=j+1) begin
            w('h3100+16*j,80000000+j); w('h3104+16*j,j*100); w('h3108+16*j,20000+j);
            r('h3100+16*j,80000000+j); r('h3104+16*j,j*100); r('h3108+16*j,20000+j);
            check(freq[j*32+:32]==80000000+j && phase[j*16+:16]==j*100 &&
                  amp[j*16+:16]==20000+j,"DDS output");
            bad(0,'h310c+16*j,0);
        end
        bad(1,'h3104,65536); bad(1,'h3108,65536);
        w('h4004,12000); w('h4000,1); check(oven&&oven_set==12000,"oven");
        bad(1,'h4004,65536); bad(1,'h5004,0); bad(1,'h5004,125000001);
        bad(1,'h5008,0); bad(1,'h5014,12);
        // Readout on actual clock edges, deliberately shortened to 8 clocks.
        w('h5004,8); w('h5008,5);
        for(j=0;j<12;j=j+1) begin
            w('h5014,j); check(ion==j,"ion id"); w('h5000,1);
            check(gate,"gate starts");
            for(k=0;k<8;k=k+1) begin
                @(negedge clk); pulse=pattern[11-j] ? (k==7) : (k>=2);
                @(posedge clk); #1;
                check(gate==(k<7),"precise window");
            end
            check(done,"completion pulse");
            @(negedge clk); pulse=0;
            r('h500c,pattern[11-j]?1:6); r('h5010,pattern[11-j]); r('h5018,2);
        end
        w('h5004,32); w('h5000,1);
        bad(1,'h5000,1); bad(1,'h5004,8); bad(1,'h5008,6); bad(1,'h5014,2);
        w('h5000,0); r('h5018,0); r('h500c,6); // last pattern bit is 0
        w('h5000,1); @(negedge clk); interlock=0;
        repeat(4) @(posedge clk); #1;
        check(!rf&&!oven&&!gate&&laser==0,"interlock disables requests");
        r('h4,0); r('hc,1); r('h5018,0); r('h2204,100); r('h500c,6);
        bad(1,'h4,1); bad(1,'hc,1);
        @(negedge clk); interlock=1; repeat(4) @(posedge clk); #1;
        bad(1,'h4,1); w('hc,1); w('h4,1);
        check(!rf&&!oven&&!gate&&laser==0,"no spontaneous restart");
        w('h1000,1); w('h4000,1); w('h3000,4095);
        w('h4,0); check(!rf&&!oven&&!gate&&laser==0,"manual disarm");
        $display("PASS %0d assertions; %0d Wishbone transactions; pattern %b",checks,transactions,pattern);
        $finish;
    end
    initial begin #100000; $fatal(1,"timeout"); end
endmodule
