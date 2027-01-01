// neQxt V2.7 — experimental digital peripheral bank, NOT a hardware safety controller.
// Wishbone Classic 32-bit, BYTE addresses, full-word transactions.
// All inputs except interlock_async are synchronous to clk.
module neqxt_peripherals #(
    parameter integer CLOCK_HZ = 125000000
)(
    input wire clk, rst,
    input wire wb_cyc, wb_stb, wb_we,
    input wire [3:0] wb_sel,
    input wire [31:0] wb_adr, wb_dat_w,
    output reg [31:0] wb_dat_r,
    output wire wb_ack, wb_err,
    input wire interlock_async,
    input wire [31:0] rf_monitor,
    input wire spad_pulse,
    output wire rf_enable, oven_enable, spad_gate,
    output wire [11:0] laser_mask,
    output wire [31:0] rf_freq_hz,
    output wire [15:0] oven_setpoint,
    output wire [767:0] dc_codes,
    output reg dc_commit,
    output wire [383:0] dds_freq_hz,
    output wire [191:0] dds_phase, dds_amp,
    output wire [3:0] ion_id,
    output reg spad_done
);
    reg armed, fault;
    (* ASYNC_REG = "TRUE" *) reg [1:0] il_sync;
    reg [1:0] il_ready;
    wire permitted = armed && il_sync[1] && !fault && !rst;
    reg rf_req, oven_req;
    reg [11:0] laser_req;
    reg [31:0] rf_freq;
    reg [15:0] oven_code;
    reg [15:0] staged [0:47], active [0:47];
    reg [31:0] epoch;
    reg [31:0] freq [0:11];
    reg [15:0] phase [0:11], amp [0:11];
    reg busy, valid, bit_result;
    reg [3:0] ion;
    reg [31:0] window_ticks, threshold, remaining, running_count, count_result;
    wire [31:0] next_count = running_count + {31'b0,spad_pulse};
    wire request = wb_cyc && wb_stb && !rst;
    reg legal;
    integer idx;
    integer i;
    wire [31:0] a = wb_adr;
    wire [31:0] d = wb_dat_w;
    assign wb_ack = request && legal;
    assign wb_err = request && !legal;
    assign rf_enable = rf_req && permitted;
    assign oven_enable = oven_req && permitted;
    assign laser_mask = permitted ? laser_req : 12'b0;
    assign spad_gate = busy && permitted;
    assign rf_freq_hz = rf_freq;
    assign oven_setpoint = oven_code;
    assign ion_id = ion;
    genvar g;
    generate
        for(g=0;g<48;g=g+1) begin: DC_OUT
            assign dc_codes[g*16 +:16] = active[g];
        end
        for(g=0;g<12;g=g+1) begin: DDS_OUT
            assign dds_freq_hz[g*32 +:32] = freq[g];
            assign dds_phase[g*16 +:16] = phase[g];
            assign dds_amp[g*16 +:16] = amp[g];
        end
    endgenerate

    // Full address decode: no high-address aliasing, no byte writes.
    // Read-only and write-only permissions are enforced before ACK.
    always @* begin
        legal = 0;
        wb_dat_r = 0;
        idx = 0;
        if (a[1:0] == 0 && wb_sel == 4'hf) begin
            case(a)
                32'h0000: begin legal = !wb_we; wb_dat_r = 32'h270; end
                32'h0004: begin legal = !wb_we || (d==0 || (d==1 && il_sync[1] && !fault)); wb_dat_r = {31'b0,armed}; end
                32'h0008: begin legal = !wb_we; wb_dat_r = {31'b0,il_sync[1]}; end
                32'h000c: begin legal = !wb_we || (d==1 && il_sync[1] && !armed); wb_dat_r = {31'b0,fault}; end
                32'h1000: begin legal = !wb_we || (d==0 || (d==1 && permitted)); wb_dat_r = {31'b0,rf_req}; end
                32'h1004: begin legal = 1; wb_dat_r = rf_freq; end
                32'h1008: begin legal = !wb_we; wb_dat_r = rf_monitor; end
                32'h2000: legal = wb_we && d==1 && permitted;
                32'h2004: begin legal = !wb_we; wb_dat_r = epoch; end
                32'h3000: begin legal = !wb_we || (d<=4095 && (d==0 || permitted)); wb_dat_r = {20'b0,laser_req}; end
                32'h4000: begin legal = !wb_we || (d==0 || (d==1 && permitted)); wb_dat_r = {31'b0,oven_req}; end
                32'h4004: begin legal = !wb_we || d<=65535; wb_dat_r = {16'b0,oven_code}; end
                32'h5000: begin legal = !wb_we || (d==0 || (d==1 && permitted && !busy)); wb_dat_r = {31'b0,busy}; end
                32'h5004: begin legal = !wb_we || (!busy && d>=1 && d<=CLOCK_HZ); wb_dat_r = window_ticks; end
                32'h5008: begin legal = !wb_we || (!busy && d>=1); wb_dat_r = threshold; end
                32'h500c: begin legal = !wb_we; wb_dat_r = count_result; end
                32'h5010: begin legal = !wb_we; wb_dat_r = {31'b0,bit_result}; end
                32'h5014: begin legal = !wb_we || (!busy && d<12); wb_dat_r = {28'b0,ion}; end
                32'h5018: begin legal = !wb_we; wb_dat_r = {30'b0,valid,busy}; end
                default: begin
                    if (a>=32'h2100 && a<32'h21c0) begin
                        idx = (a-32'h2100)>>2;
                        legal = !wb_we || d<=65535;
                        wb_dat_r = {16'b0,staged[idx]};
                    end else if (a>=32'h2200 && a<32'h22c0) begin
                        idx = (a-32'h2200)>>2;
                        legal = !wb_we;
                        wb_dat_r = {16'b0,active[idx]};
                    end else if (a>=32'h3100 && a<32'h31c0) begin
                        idx = (a-32'h3100)>>4;
                        case(a[3:0])
                            0: begin legal=1; wb_dat_r=freq[idx]; end
                            4: begin legal=!wb_we || d<=65535; wb_dat_r={16'b0,phase[idx]}; end
                            8: begin legal=!wb_we || d<=65535; wb_dat_r={16'b0,amp[idx]}; end
                            default: legal=0;
                        endcase
                    end
                end
            endcase
        end
    end

    always @(posedge clk) begin
        if (rst) begin
            il_sync <= 0; il_ready <= 0;
        end else begin
            il_sync <= {il_sync[0],interlock_async};
            il_ready <= {il_ready[0],1'b1};
        end
    end
    always @(posedge clk) begin
        if (rst) begin
            armed<=0; fault<=0; rf_req<=0; oven_req<=0; laser_req<=0;
            rf_freq<=35000000; oven_code<=0; epoch<=0; dc_commit<=0;
            busy<=0; valid<=0; bit_result<=0; ion<=0; spad_done<=0;
            window_ticks<=CLOCK_HZ/500; threshold<=5; remaining<=0;
            running_count<=0; count_result<=0;
            for(i=0;i<48;i=i+1) begin staged[i]<=32768; active[i]<=32768; end
            for(i=0;i<12;i=i+1) begin freq[i]<=0; phase[i]<=0; amp[i]<=0; end
        end else begin
            dc_commit<=0; spad_done<=0;
            if (busy && permitted && !(wb_ack && wb_we &&
                ((a==32'h0004 && d==0) || (a==32'h5000 && d==0)))) begin
                running_count<=next_count;
                remaining<=remaining-1;
                if (remaining==1) begin
                    count_result<=next_count;
                    bit_result<=next_count<threshold;
                    busy<=0; valid<=1; spad_done<=1;
                end
            end
            if (wb_ack && wb_we) begin
                case(a)
                    32'h0004: begin
                        armed<=d[0];
                        if (!d[0]) begin
                            rf_req<=0; oven_req<=0; laser_req<=0;
                            if (busy) begin busy<=0; valid<=0; spad_done<=0; end
                        end
                    end
                    32'h000c: fault<=0;
                    32'h1000: rf_req<=d[0];
                    32'h1004: rf_freq<=d;
                    32'h2000: begin
                        for(i=0;i<48;i=i+1) active[i]<=staged[i];
                        epoch<=epoch+1; dc_commit<=1;
                    end
                    32'h3000: laser_req<=d[11:0];
                    32'h4000: oven_req<=d[0];
                    32'h4004: oven_code<=d[15:0];
                    32'h5000: begin
                        if(d[0]) begin busy<=1; valid<=0; remaining<=window_ticks; running_count<=0; end
                        else if(busy) begin busy<=0; valid<=0; spad_done<=0; end
                    end
                    32'h5004: window_ticks<=d;
                    32'h5008: threshold<=d;
                    32'h5014: ion<=d[3:0];
                    default: begin
                        if(a>=32'h2100 && a<32'h21c0) staged[idx]<=d[15:0];
                        else if(a>=32'h3100 && a<32'h31c0) begin
                            case(a[3:0])
                                0: freq[idx]<=d;
                                4: phase[idx]<=d[15:0];
                                8: amp[idx]<=d[15:0];
                                default: ;
                            endcase
                        end
                    end
                endcase
            end
            // Synchronized interlock has priority over all writes.
            // Retains DC codes; no claim that these are safe physical voltages.
            if (il_ready[1] && !il_sync[1]) begin
                fault<=1; armed<=0; rf_req<=0; oven_req<=0; laser_req<=0;
                if(busy) begin busy<=0; valid<=0; spad_done<=0; end
            end
        end
    end
endmodule
