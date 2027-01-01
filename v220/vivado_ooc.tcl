# Native AMD Vivado implementation of the Yosys synthesized SoC.
# OOC only; no physical package pin allocation and no bitstream.
if {$argc != 2} { error "usage: -tclargs mapped.edif output_directory" }
set netlist [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
if {![file isfile $netlist]} { error "missing EDIF" }
file mkdir $out
set part xc7a100tfgg484-3
set top neqxt_soc_v210
if {[llength [get_parts -quiet $part]] != 1} { error "Artix-7 part not installed" }
set f [open [file join $out tool.txt] w]
puts $f "Vivado [version -short] | $part | OOC | 125 MHz target | input $netlist"
close $f
read_edif $netlist
link_design -mode out_of_context -part $part -top $top
if {[llength [get_ports -quiet clk]] != 1} { error "missing clock port" }
create_clock -name sys_clk -period 8.000 [get_ports clk]
# Deliberately do not claim boundary I/O delay or exempt asynchronous paths.
# These need board-level wrappers and verified electrical pinout.
report_utilization -file [file join $out linked_utilization.rpt]
write_checkpoint -force [file join $out linked.dcp]
opt_design
place_design
report_utilization -file [file join $out placed_utilization.rpt]
write_checkpoint -force [file join $out placed.dcp]
phys_opt_design
route_design
report_route_status -file [file join $out route_status.rpt]
report_utilization -file [file join $out routed_utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $out routed_timing.rpt]
report_clock_utilization -file [file join $out clocks.rpt]
report_drc -file [file join $out drc.rpt]
write_checkpoint -force [file join $out routed.dcp]
# Setup/hold summary for constrained paths only. No board-level timing claim.
set f [open [file join $out timing_gate.txt] w]
foreach mode {max min} {
    set paths [get_timing_paths -delay_type $mode -max_paths 1 -nworst 1]
    if {[llength $paths] != 1} { close $f; error "no constrained timing paths for $mode" }
    set slack [get_property SLACK [lindex $paths 0]]
    puts $f "$mode slack_ns=$slack"
    if {$slack < 0} { close $f; error "negative $mode slack; inspect reports" }
}
puts $f "Constrained worst setup and hold path nonnegative; not full timing closure."
close $f
puts "V220_OOC_REPORTS_READY (not a bitstream or board qualification)"
