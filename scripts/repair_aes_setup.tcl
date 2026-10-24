if {[catch {
    set root [file dirname [file dirname [file normalize [info script]]]]
    cd $root
    set base "$root/results/electrical_repair/benchmark_v1/aes"
    set output "$base/setup_repair"
    file mkdir $output

    set_thread_count 4
    read_liberty /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
    read_db "$base/post_repair.odb"
    read_sdc "$base/constraint.sdc"
    source constraints/benchmark_v1/profile.tcl
    source technology/nangate45/setRC.tcl
    estimate_parasitics -placement

    repair_timing -setup -verbose
    detailed_placement
    check_placement -verbose
    estimate_parasitics -placement -spef_file "$output/post_repair.spef"

    report_check_types -max_capacitance -max_slew -violators \
        -digits 6 > "$output/electrical.rpt"
    report_checks -path_delay max -digits 6 > "$output/setup.rpt"
    report_checks -path_delay min -digits 6 > "$output/hold.rpt"

    write_db "$output/post_repair.odb"
    write_verilog "$output/post_repair.v"
    puts "SETUP_REPAIR_CANDIDATE_SAVED: $output"
} message]} {
    puts stderr "SETUP_REPAIR_FAILED: $message"
    exit 1
}
