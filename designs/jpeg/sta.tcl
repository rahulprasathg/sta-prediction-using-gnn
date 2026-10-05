read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog netlist.v
link_design jpeg_encoder
read_sdc constraint.sdc
report_checks -path_delay max
report_wns
report_tns
