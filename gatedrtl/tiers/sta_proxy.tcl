# Proxy STA on the ORFS synthesized netlist (no placement): ideal clocks, wire RC from setRC.tcl is unused
# because there is no placement; delays are cell + pin-load only. Emits "GR_METRIC key value" lines.
set results $::env(GR_RESULTS)
read_liberty $::env(PLATFORM_DIR)/lib/NangateOpenCellLibrary_typical.lib
read_db $results/1_synth.odb
read_sdc $results/1_synth.sdc
source $::env(PLATFORM_DIR)/setRC.tcl

puts "GR_BEGIN_SLACK"
report_worst_slack -max -digits 4
report_worst_slack -min -digits 4
report_tns -digits 4
puts "GR_END_SLACK"
# Critical path details are parsed from the report by gatedrtl.tiers.synth
report_checks -path_delay max -format full_clock_expanded -digits 4 > $::env(GR_WORK)/proxy_timing.rpt
