// Experimental simulation SoC. Not a Kasli implementation or hardware safety controller.
// 64 KiB local RAM, Ibex direct instruction port, data via OBI-Wishbone.
// 0x0000..0x5fff: unchanged V2.7 peripheral bank. 0x6000: simulation sim_mailbox only.
module neqxt_soc(
 input logic clk,rst,interlock_ok,spad_pulse,
 output logic [31:0] sim_mailbox, transactions, errors,
 output wire rf_enable, oven_enable, spad_gate,
 output wire [11:0] laser_mask,
 output wire [15:0] dc0,
 output wire cpu_fault,
 output wire [31:0] dbg_i_addr,dbg_i_data,dbg_pc,dbg_exception_pc,
 output wire [5:0] dbg_flags
);
 localparam logic [31:0] RAM_BASE=32'h00100000;
 logic [31:0] ram[0:16383];
 initial $readmemh("firmware.hex",ram);
 logic i_req,i_gnt,i_valid,i_err;
 logic [31:0] i_addr,i_data;
 logic d_req,d_gnt,d_valid,d_err,d_we;
 logic [3:0] d_be;
 logic [31:0] d_addr,d_wdata,d_rdata;
 logic cyc,stb,we,ack,err;
 logic [31:0] addr,wdata,rdata;
 logic [3:0] sel;
 logic p_ack,p_err,ram_ack;
 logic [31:0] p_rdata,ram_rdata;
 wire ram_selected=(addr[31:16]==RAM_BASE[31:16]) && addr[1:0]==0;
 wire peripheral_selected=addr<32'h00006000;
 wire mailbox_selected=addr==32'h00006000 && sel==4'hf;
 wire transfer=cyc&&stb;
 wire [767:0] dc_codes;
 wire double_fault,major_internal,major_bus;
 ibex_pkg::crash_dump_t cpu_dump;
 assign dbg_i_addr=i_addr; assign dbg_i_data=i_data;
 assign dbg_pc=cpu_dump.current_pc; assign dbg_exception_pc=cpu_dump.exception_pc;
 assign dbg_flags={double_fault,major_internal,major_bus,i_valid,i_err,i_req};
 assign cpu_fault=double_fault|major_internal|major_bus;
 assign dc0=dc_codes[15:0];
 assign i_gnt=i_req&&!rst;
 always_ff @(posedge clk) begin
   if(rst) begin i_valid<=0; i_data<=0; i_err<=0; end else begin
     i_valid<=i_gnt;
     if(i_gnt) begin
       i_err<=i_addr[31:16]!=RAM_BASE[31:16] || i_addr[1:0]!=0;
       i_data<=i_addr[31:16]==RAM_BASE[31:16] ? ram[i_addr[15:2]] : 32'b0;
     end
   end
 end
 // RAM Wishbone slave: synchronous data port, byte writes and one ACK.
 integer k;
 always_ff @(posedge clk) begin
   if(rst) begin ram_ack<=0; ram_rdata<=0; sim_mailbox<=0; transactions<=0; errors<=0; end
   else begin
     ram_ack<=0;
     if(transfer && ram_selected && !ram_ack) begin
       ram_ack<=1; ram_rdata<=ram[addr[15:2]];
       for(k=0;k<4;k=k+1) if(we && sel[k]) ram[addr[15:2]][k*8+:8]<=wdata[k*8+:8];
     end
     if(transfer && (ack||err)) begin
       transactions<=transactions+1;
       if(err) errors<=errors+1;
       if(ack && mailbox_selected && we) sim_mailbox<=wdata;
     end
   end
 end
 always_comb begin
   ack=0; err=0; rdata=0;
   if(transfer) begin
     if(peripheral_selected) begin ack=p_ack;err=p_err;rdata=p_rdata;end
     else if(ram_selected) begin ack=ram_ack;rdata=ram_rdata;end
     else if(mailbox_selected) begin ack=1;rdata=sim_mailbox;end
     else err=1;
   end
 end
 obi_wb bridge(.clk,.rst,.req(d_req),.we(d_we),.addr(d_addr),.wdata(d_wdata),.be(d_be),
   .gnt(d_gnt),.rvalid(d_valid),.err(d_err),.rdata(d_rdata),.cyc,.stb,.wb_we(we),
   .wb_addr(addr),.wb_wdata(wdata),.sel,.ack,.wb_err(err),.wb_rdata(rdata));
 neqxt_peripherals peripherals(
   .clk,.rst,.wb_cyc(cyc&&peripheral_selected),.wb_stb(stb&&peripheral_selected),
   .wb_we(we),.wb_sel(sel),.wb_adr(addr),.wb_dat_w(wdata),.wb_dat_r(p_rdata),
   .wb_ack(p_ack),.wb_err(p_err),.interlock_async(interlock_ok),.rf_monitor(32'h12345678),
   .spad_pulse,.rf_enable,.oven_enable,.spad_gate,.laser_mask,.rf_freq_hz(),
   .oven_setpoint(),.dc_codes,.dc_commit(),.dds_freq_hz(),.dds_phase(),.dds_amp(),
   .ion_id(),.spad_done());
 ibex_top #(
   .BaseIsa(ibex_pkg::BaseIsaRV32I),.RV32M(ibex_pkg::RV32MFast),
   .RV32B(ibex_pkg::RV32BNone),.RV32ZC(ibex_pkg::RV32Zca),.RegFile(ibex_pkg::RegFileFF),
   .ICache(0),.SecureIbex(0),.PMPEnable(0)
 ) cpu(
   .clk_i(clk),.rst_ni(!rst),.test_en_i(1'b0),.scan_rst_ni(1'b1),
   .ram_cfg_icache_tag_i('{default:prim_ram_1p_pkg::RAM_1P_CFG_REQ_DEFAULT}),
   .ram_cfg_icache_tag_o(),.ram_cfg_icache_data_i('{default:prim_ram_1p_pkg::RAM_1P_CFG_REQ_DEFAULT}),
   .ram_cfg_icache_data_o(),.hart_id_i(32'b0),.boot_addr_i(RAM_BASE),.trvk_heap_base_addr_i('0),
   .instr_req_o(i_req),.instr_gnt_i(i_gnt),.instr_rvalid_i(i_valid),.instr_addr_o(i_addr),
   .instr_rdata_i(i_data),.instr_rdata_intg_i('0),.instr_err_i(i_err),
   .data_req_o(d_req),.data_gnt_i(d_gnt),.data_rvalid_i(d_valid),.data_we_o(d_we),
   .data_be_o(d_be),.data_addr_o(d_addr),.data_wdata_o(d_wdata),.data_wdata_intg_o(),
   .data_rdata_i(d_rdata),.data_rdata_intg_i('0),.data_err_i(d_err),
   .data_tag_o(),.data_tag_i(ibex_pkg::IbexMuBiOff),
   .trvk_revbm_req_o(),.trvk_revbm_gnt_i(1'b0),.trvk_revbm_rvalid_i(1'b0),
   .trvk_revbm_addr_o(),.trvk_revbm_rdata_i('0),.trvk_revbm_rdata_intg_i('0),.trvk_revbm_err_i(1'b0),
   .irq_software_i(1'b0),.irq_timer_i(1'b0),.irq_external_i(1'b0),.irq_fast_i('0),.irq_nm_i(1'b0),
   .scramble_key_valid_i(1'b0),.scramble_key_i('0),.scramble_nonce_i('0),.scramble_req_o(),
   .debug_req_i(1'b0),.crash_dump_o(cpu_dump),.double_fault_seen_o(double_fault),
   .fetch_enable_i(ibex_pkg::IbexMuBiOn),.mcounteren_writable_i(ibex_pkg::IbexMuBiOn),
   .alert_minor_o(),.alert_major_internal_o(major_internal),.alert_major_bus_o(major_bus),.core_sleep_o(),
   .lockstep_cmp_en_o(),.data_req_shadow_o(),.data_we_shadow_o(),.data_be_shadow_o(),
   .data_addr_shadow_o(),.data_wdata_shadow_o(),.data_wdata_intg_shadow_o(),
   .instr_req_shadow_o(),.instr_addr_shadow_o(),.trvk_revbm_req_shadow_o(),.trvk_revbm_addr_shadow_o(),
   .cheriot_enable_i(ibex_pkg::IbexMuBiOff),.cheriot_enable_shadow_i(ibex_pkg::IbexMuBiOff),
   .cheriot_enable_cmp_i(ibex_pkg::IbexMuBiOff)
 );
endmodule
