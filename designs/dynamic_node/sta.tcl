read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog netlist.v
link_design dynamic_node_top_wrap
read_sdc constraint.sdc
report_checks -path_delay max
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 6 > endpoint_checks.json
report_wns
report_tns
