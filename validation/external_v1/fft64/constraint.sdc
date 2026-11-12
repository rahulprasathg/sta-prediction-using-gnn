current_design fft_64p_16b_top
create_clock -name clk -period 2.0 [get_ports clk]
set_input_delay -clock clk 0.4 [all_inputs -no_clocks]
set_output_delay -clock clk 0.4 [all_outputs]
