if {[catch {
cd {/home/rahul/fyp}
set_thread_count 4
read_lef technology/nangate45/lef/NangateOpenCellLibrary.tech.lef
read_lef technology/nangate45/lef/NangateOpenCellLibrary.macro.lef
read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
read_verilog /home/rahul/fyp/results/independent_validation_v1/fresh_divider16/mapped.v
link_design fresh_divider16
read_sdc /home/rahul/fyp/validation/independent_v1/fresh_divider16/constraint.sdc
source /home/rahul/fyp/constraints/benchmark_v1/profile.tcl
initialize_floorplan -utilization 30 -aspect_ratio 1.0 -core_space 2 -site FreePDK45_38x28_10R_NP_162NW_34O
make_tracks
source technology/nangate45/setRC.tcl
place_pins -hor_layers metal3 -ver_layers metal2
global_placement -density 0.40
detailed_placement
check_placement -verbose
estimate_parasitics -placement
buffer_ports -inputs -buffer_cell BUF_X1
repair_design -verbose
detailed_placement
check_placement -verbose
estimate_parasitics -placement -spef_file /home/rahul/fyp/results/independent_validation_v1/fresh_divider16/post_repair.spef
write_verilog /home/rahul/fyp/results/independent_validation_v1/fresh_divider16/post_repair.v
puts PHYSICAL_INPUTS_SAVED
} message]} {puts stderr "PREPARATION_FAILED: $message"; exit 1}
