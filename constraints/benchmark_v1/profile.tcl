# Experimental Nangate45 typical profile; source AFTER the original SDC.
# Units: ns and fF, from Nangate45_typ.lib. No I/O delays or exceptions changed.
set_driving_cell -lib_cell BUF_X1 -from_pin A -pin Z \
    -input_transition_rise 0.040 -input_transition_fall 0.040 \
    [all_inputs -no_clocks]
# Four times the BUF_X1/A scalar capacitance (0.974659 fF).
set_load -pin_load 3.898636 [all_outputs]
# Ideal clock topology remains; transition is explicitly modeled.
set_clock_transition 0.040 [get_clocks *]
set_clock_uncertainty -setup 0.050 [get_clocks *]
set_clock_uncertainty -hold 0.020 [get_clocks *]
