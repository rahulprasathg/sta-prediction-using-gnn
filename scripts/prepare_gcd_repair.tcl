if {[catch {
    set root [file dirname [file dirname [file normalize [info script]]]]
    cd $root
    set output "$root/results/electrical_repair/gcd"
    file mkdir $output

    set_thread_count 4

    read_lef technology/nangate45/lef/NangateOpenCellLibrary.tech.lef
    read_lef technology/nangate45/lef/NangateOpenCellLibrary.macro.lef
    read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
    read_verilog designs/gcd/netlist.v
    link_design gcd
    read_sdc designs/gcd/constraint.sdc

    # Preserve the starting circuit and constraints.
    file copy -force designs/gcd/netlist.v "$output/original_netlist.v"
    file copy -force designs/gcd/constraint.sdc "$output/constraint.sdc"

    report_check_types -max_capacitance -max_slew -violators \
        -digits 6 > "$output/pin_load_only.rpt"

    initialize_floorplan \
        -utilization 30 \
        -aspect_ratio 1.0 \
        -core_space 2 \
        -site FreePDK45_38x28_10R_NP_162NW_34O

    make_tracks
    source technology/nangate45/setRC.tcl

    place_pins -hor_layers metal3 -ver_layers metal2

    # No timing-driven resizing during this reference placement.
    global_placement -density 0.40
    detailed_placement
    check_placement -verbose

    estimate_parasitics -placement

    report_check_types -max_capacitance -max_slew -violators \
        -digits 6 > "$output/pre_repair_electrical.rpt"
    report_checks -path_delay max -digits 6 \
        > "$output/pre_repair_timing.rpt"

    write_db "$output/pre_repair.odb"
    write_verilog "$output/pre_repair.v"

    puts "PRE_REPAIR_REFERENCE_SAVED: $output"
} message]} {
    puts stderr "PREPARATION_FAILED: $message"
    exit 1
}