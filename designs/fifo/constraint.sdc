current_design fifo
create_clock -name wclk -period 4 [get_ports wclk]
create_clock -name rclk -period 4 [get_ports rclk]
set_clock_groups -asynchronous -group {wclk} -group {rclk}

set_input_delay -clock wclk 0.4 [get_ports {wdata winc wrst_n}]
set_input_delay -clock rclk 0.4 [get_ports {rinc rrst_n}]
set_output_delay -clock wclk 0.4 [get_ports wfull]
set_output_delay -clock rclk 0.4 [get_ports {rdata rempty}]
