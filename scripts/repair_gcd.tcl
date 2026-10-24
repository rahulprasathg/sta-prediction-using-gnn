if {[catch {
    set root [file dirname [file dirname [file normalize [info script]]]]
    cd $root
    set output "$root/results/electrical_repair/gcd"
    set_thread_count 4
    read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
    read_db "$output/pre_repair.odb"
    read_sdc "$output/constraint.sdc"
    source technology/nangate45/setRC.tcl
    estimate_parasitics -placement
    report_check_types -max_capacitance -max_slew -violators -digits 6 > "$output/reloaded_pre_repair_electrical.rpt"
    repair_design -verbose
    detailed_placement
    check_placement -verbose
    estimate_parasitics -placement -spef_file "$output/post_repair.spef"
    report_check_types -max_capacitance -max_slew -violators -digits 6 > "$output/post_repair_electrical.rpt"
    report_checks -path_delay max -digits 6 > "$output/post_repair_timing.rpt"
    write_db "$output/post_repair.odb"
    write_verilog "$output/post_repair.v"
    puts "REPAIR_CANDIDATE_SAVED: $output"
} message]} {
    puts stderr "REPAIR_FAILED: $message"
    exit 1
}
