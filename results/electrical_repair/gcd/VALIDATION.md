# GCD repair candidate validation — 2026-10-19

The candidate is separate from the original designs and ML datasets.

- OpenROAD inserted three buffers; 250 cells were legally placed.
- Placement-estimated capacitance violations decreased from 3 to 0; slew violations remain 0.
- Standalone OpenSTA read the exported candidate Verilog and SPEF: worst setup slack +0.824621 ns; worst reported min-path slack +0.109392 ns.
- Yosys used functional Liberty models, not blackboxes, and proved all 928 equivalence points. The unused library clock-gating cell lacking an output function was skipped during library import.
- All 53 endpoint identities match the original report: 35 register D pins and 18 output bits. All expected register/output endpoints have labels.
- Reported data-path cell edges exist in the graph. Cutting register outputs leaves an acyclic graph. Candidate graph has 268 nodes and 567 edges.
- check_setup -verbose emitted no diagnostics. Original netlist and constraints match their saved copies byte-for-byte.

## Scope and outstanding work

This is a typical Nangate45, placement-estimated-RC experiment. Clock clk remains ideal with period 2 ns. Existing input/output delays are 0.4 ns; no separate min/max I/O budgets, input driver/transition model, external output load, or clock uncertainty are specified in the supplied SDC. The min-path result therefore uses those existing assumptions and is not a completed hold-signoff claim. There is no routed extraction, clock-tree implementation, or multi-corner validation. These environmental assumptions must be specified from the project requirements before claiming realistic interface timing or signoff. Zero cap/slew violations do not by themselves prove every library table lookup is within its characterized range.

No repaired labels have replaced the original ML datasets. Other designs have not yet been repaired by this flow.

## Reproduction

From /home/rahul/fyp:

    yosys -Q -T -s results/electrical_repair/gcd/equivalence.ys
    /home/rahul/OpenSTA/build/sta -no_init -exit results/electrical_repair/gcd/validate_sta.tcl
    ./venv/bin/python scripts/build_dataset.py results/electrical_repair/gcd/post_repair.v results/electrical_repair/gcd/endpoint_checks.json results/electrical_repair/gcd/labeled_graph.json
    ./venv/bin/python scripts/validate_gcd_repair.py

Saved evidence: equivalence.log, validation_sta.log, validation_summary.json, endpoint_checks.json, post_repair_electrical.rpt, post_repair_timing.rpt.
