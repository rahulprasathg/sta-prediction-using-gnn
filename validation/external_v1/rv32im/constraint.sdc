current_design riscv_core
create_clock -name clk_i -period 2.0 [get_ports clk_i]
set_input_delay -clock clk_i 0.4 [all_inputs -no_clocks]
set_output_delay -clock clk_i 0.4 [all_outputs]
