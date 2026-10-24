read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog /home/rahul/fyp/results/electrical_repair/automated_v1/ethmac/post_repair_constant_fixed.v
link_design eth_top
read_sdc /home/rahul/fyp/results/electrical_repair/automated_v1/ethmac/constraint.sdc
source /home/rahul/fyp/constraints/benchmark_v1/profile.tcl
read_spef /home/rahul/fyp/results/electrical_repair/automated_v1/ethmac/post_repair.spef
check_setup -verbose
report_check_types -max_capacitance -max_slew -violators -digits 6 > /home/rahul/fyp/results/electrical_repair/automated_v1/ethmac/constant_fixed/independent_electrical.rpt
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 6 > /home/rahul/fyp/results/electrical_repair/automated_v1/ethmac/constant_fixed/endpoint_checks.json
report_checks -path_delay min -digits 6
report_checks -path_delay max -digits 6 > /home/rahul/fyp/results/electrical_repair/automated_v1/ethmac/constant_fixed/independent_setup.rpt
puts VALIDATION_REPORTS_SAVED
exit
