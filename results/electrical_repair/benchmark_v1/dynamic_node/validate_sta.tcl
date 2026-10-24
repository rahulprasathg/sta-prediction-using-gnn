read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog /home/rahul/fyp/results/electrical_repair/benchmark_v1/dynamic_node/post_repair.v
link_design dynamic_node_top_wrap
read_sdc /home/rahul/fyp/results/electrical_repair/benchmark_v1/dynamic_node/constraint.sdc
source /home/rahul/fyp/constraints/benchmark_v1/profile.tcl
read_spef /home/rahul/fyp/results/electrical_repair/benchmark_v1/dynamic_node/post_repair.spef
check_setup -verbose
report_check_types -max_capacitance -max_slew -violators -digits 6
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 6 > /home/rahul/fyp/results/electrical_repair/benchmark_v1/dynamic_node/endpoint_checks.json
report_checks -path_delay min -digits 6
exit
