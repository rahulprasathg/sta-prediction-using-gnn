current_design eth_top

# Dataset assumptions: WB 25 ns; TX/RX 40 ns; independent clocks.
create_clock -name wb_clk_i -period 25 [get_ports wb_clk_i]
create_clock -name mtx_clk_pad_i -period 40 [get_ports mtx_clk_pad_i]
create_clock -name mrx_clk_pad_i -period 40 [get_ports mrx_clk_pad_i]

set_clock_groups -asynchronous \
    -group [get_clocks wb_clk_i] \
    -group [get_clocks mtx_clk_pad_i] \
    -group [get_clocks mrx_clk_pad_i]
    # Wishbone inputs
set_input_delay -max 1 -clock wb_clk_i [get_ports {
    wb_dat_i* wb_adr_i* wb_sel_i*
    wb_we_i wb_cyc_i wb_stb_i
    m_wb_dat_i* m_wb_ack_i m_wb_err_i
}]

# Wishbone outputs and interrupt
set_output_delay -max 1 -clock wb_clk_i [get_ports {
    wb_dat_o* wb_err_o wb_ack_o
    m_wb_adr_o* m_wb_sel_o* m_wb_we_o m_wb_dat_o*
    m_wb_cyc_o m_wb_stb_o int_o
}]

# PHY receive inputs
set_input_delay -max 1 -clock mrx_clk_pad_i [get_ports {
    mrxd_pad_i* mrxdv_pad_i mrxerr_pad_i
}]

# PHY transmit outputs
set_output_delay -max 1 -clock mtx_clk_pad_i [get_ports {
    mtxd_pad_o* mtxen_pad_o mtxerr_pad_o
}]
# Shared PHY controls: 1 ns experimental input-delay assumption.
set_input_delay -max 1 -clock mtx_clk_pad_i \
    [get_ports {mcrs_pad_i mcoll_pad_i}]
set_input_delay -max 1 -clock mrx_clk_pad_i -add_delay \
    [get_ports mcoll_pad_i]

# Simplified core-level management timing relative to Wishbone.
# These assumptions do not model the external MDIO protocol timing.
set_input_delay -max 1 -clock wb_clk_i [get_ports md_pad_i]
set_output_delay -max 1 -clock wb_clk_i \
    [get_ports {mdc_pad_o md_pad_o md_padoe_o}]

# Dataset scope: normal data operation; exclude external reset timing.
set_false_path -from [get_ports wb_rst_i]