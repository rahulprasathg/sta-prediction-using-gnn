current_design s510_bench
create_clock -name blif_clk_net -period 2 [get_ports blif_clk_net]
set_input_delay -clock blif_clk_net [expr 2*0.2] [all_inputs -no_clocks]
set_output_delay -clock blif_clk_net [expr 2*0.2] [all_outputs]
