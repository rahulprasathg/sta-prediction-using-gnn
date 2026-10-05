current_design dynamic_node_top_wrap
create_clock -name clk -period 2.0 [get_ports clk]
set_input_delay -clock clk [expr 2.0*0.2] [all_inputs -no_clocks]
set_output_delay -clock clk [expr 2.0*0.2] [all_outputs]
