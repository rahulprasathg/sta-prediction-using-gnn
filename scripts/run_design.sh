#!/bin/bash
# run_design.sh - synthesize a design (Yosys) and run timing analysis (OpenSTA)
# Usage: ./run_design.sh <design_folder> <top_module> <clock_period_ns> [clock_port]

set -eo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"  # stop immediately if any command fails

DESIGN_DIR=$1
TOP_MODULE=$2
CLK_PERIOD=$3
CLK_PORT=${4:-clk}   # defaults to "clk" if not given

LIB=/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib

if [ -z "$DESIGN_DIR" ] || [ -z "$TOP_MODULE" ] || [ -z "$CLK_PERIOD" ]; then
  echo "Usage: ./run_design.sh <design_folder> <top_module> <clock_period_ns> [clock_port]"
  exit 1
fi

cd "$DESIGN_DIR"
echo "=== $TOP_MODULE in $DESIGN_DIR — clock period ${CLK_PERIOD}ns ==="

# 1. Build the Yosys synthesis script from whatever .v files are here
VERILOG_FILES=$(ls *.v | grep -v netlist.v)
{
  for f in $VERILOG_FILES; do echo "read_verilog -I. -Iinclude $f"; done
  echo "synth -flatten -top $TOP_MODULE"
  echo "dfflibmap -liberty $LIB"
  echo "abc -liberty $LIB"
  echo "write_verilog -noattr netlist.v"
  echo "stat"
} > synth.ys

yosys synth.ys | tee synth.log

# 2. Build the SDC constraint
cat > constraint.sdc << EOF
current_design $TOP_MODULE
create_clock -name $CLK_PORT -period $CLK_PERIOD [get_ports $CLK_PORT]
set_input_delay -clock $CLK_PORT [expr $CLK_PERIOD*0.2] [all_inputs -no_clocks]
set_output_delay -clock $CLK_PORT [expr $CLK_PERIOD*0.2] [all_outputs]
EOF

# 3. Build the OpenSTA script
cat > sta.tcl << EOF
read_liberty $LIB
read_verilog netlist.v
link_design $TOP_MODULE
read_sdc constraint.sdc
report_checks -path_delay max
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 6 > endpoint_checks.json
report_wns
report_tns
EOF

/home/rahul/OpenSTA/build/sta -exit sta.tcl | tee sta.log
"$SCRIPT_DIR/../venv/bin/python" "$SCRIPT_DIR/build_dataset.py" \
  netlist.v endpoint_checks.json labeled_graph.json
  

echo "=== Done. See synth.log and sta.log in $DESIGN_DIR ==="