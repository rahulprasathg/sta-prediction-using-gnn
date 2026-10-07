current_design eth_top
create_clock -name wb_clk_i -period 25 [get_ports wb_clk_i]
set_input_delay -clock wb_clk_i [expr 5*0.2] [all_inputs -no_clocks]
set_output_delay -clock wb_clk_i [expr 5*0.2] [all_outputs]
