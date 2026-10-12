current_design fifo

create_clock -name wclk -period 4 [get_ports wclk]
create_clock -name rclk -period 4 [get_ports rclk]
set_clock_groups -asynchronous \
    -group [get_clocks wclk] \
    -group [get_clocks rclk]

set_input_delay -max 0.4 -clock wclk [get_ports {wdata* winc}]
set_input_delay -max 0.4 -clock rclk [get_ports rinc]

set_output_delay -max 0.4 -clock wclk [get_ports wfull]
set_output_delay -max 0.4 -clock rclk [get_ports {rdata* rempty}]

# Normal data-operation dataset: exclude external reset timing.
set_false_path -from [get_ports {wrst_n rrst_n}]