if {[catch {
read_liberty {/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib}
read_verilog {/home/rahul/fyp/designs/dynamic_node/netlist.v}
link_design dynamic_node_top_wrap
read_sdc {/home/rahul/fyp/designs/dynamic_node/constraint.sdc}
source {/home/rahul/fyp/constraints/benchmark_v1/profile.tcl}
puts BEGIN_CAP
report_check_types -max_capacitance -violators -digits 6
puts END_CAP
puts BEGIN_SLEW
report_check_types -max_slew -violators -digits 6
puts END_SLEW
puts BEGIN_SETUP
report_checks -path_delay max -digits 6
puts END_SETUP
puts BEGIN_COVERAGE
check_setup -verbose
puts END_COVERAGE

} message]} {puts stderr "AUDIT_FAILED: $message"; exit 1}
exit
