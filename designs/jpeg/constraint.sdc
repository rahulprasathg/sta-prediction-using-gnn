current_design jpeg_encoder
create_clock -name clk -period 10 [get_ports clk]
set_input_delay -clock clk [expr 1.0*0.2] [all_inputs -no_clocks]
set_output_delay -clock clk [expr 1.0*0.2] [all_outputs]
