read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog /home/rahul/fyp/results/external_validation_v1/fma32/post_repair_constants_v1.v
link_design fma32
read_sdc /home/rahul/fyp/results/external_validation_v1/fma32/constraint.sdc
source /home/rahul/fyp/constraints/benchmark_v1/profile.tcl
read_spef /home/rahul/fyp/results/external_validation_v1/fma32/post_repair.spef
check_setup -verbose
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 9 > /home/rahul/fyp/results/external_validation_v1/fma32/reference_joint_v1/reference_checks.json
report_check_types -max_capacitance -max_slew -violators -digits 6 > /home/rahul/fyp/results/external_validation_v1/fma32/reference_joint_v1/electrical.rpt
puts REFERENCE_SAVED
exit
