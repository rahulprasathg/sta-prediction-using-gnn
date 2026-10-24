read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog /home/rahul/fyp/results/electrical_repair/gcd/post_repair.v
link_design gcd
read_sdc /home/rahul/fyp/designs/gcd/constraint.sdc
read_spef /home/rahul/fyp/results/electrical_repair/gcd/post_repair.spef
source /home/rahul/fyp/constraints/benchmark_v1/profile.tcl
check_setup -verbose
report_check_types -max_capacitance -max_slew -violators -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/benchmark_v1/electrical.rpt
report_checks -path_delay max -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/benchmark_v1/setup.rpt
report_checks -path_delay min -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/benchmark_v1/hold.rpt
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/benchmark_v1/endpoint_checks.json
write_sdc -digits 9 /home/rahul/fyp/results/constraint_profile/gcd/benchmark_v1/effective.sdc
exit
