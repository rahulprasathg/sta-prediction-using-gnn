current_design aes_cipher_top
create_clock -name clk -period 1.55 [get_ports clk]
set_input_delay -clock clk [expr 1.55*0.2] [all_inputs -no_clocks]
set_output_delay -clock clk [expr 1.55*0.2] [all_outputs]
