read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog /home/rahul/fyp/results/electrical_repair/gcd/post_repair.v
link_design gcd
read_sdc /home/rahul/fyp/designs/gcd/constraint.sdc
read_spef /home/rahul/fyp/results/electrical_repair/gcd/post_repair.spef
check_setup -verbose
report_check_types -max_capacitance -max_slew -violators -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/baseline/electrical.rpt
report_checks -path_delay max -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/baseline/setup.rpt
report_checks -path_delay min -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/baseline/hold.rpt
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 6 > /home/rahul/fyp/results/constraint_profile/gcd/baseline/endpoint_checks.json
write_sdc -digits 9 /home/rahul/fyp/results/constraint_profile/gcd/baseline/effective.sdc
exit
