# Daily Log

## Note
docs/ was accidentally lost on Sep 14, 2026 (no git commits existed yet to recover from). Recreated from memory. Committing to git from now on after every session to prevent this happening again.

## Update — 2026-10-08: GCD pipeline automation

- Automated GCD synthesis, OpenSTA reporting, and labeled graph generation
  through scripts/run_design.sh.
- OpenSTA exports endpoint checks to endpoint_checks.json.
- Added build_endpoint_graph.py to represent output ports as graph nodes.
- Added build_dataset.py to attach endpoint slack labels and save
  labeled_graph.json.
- Verified current GCD netlist: 247 cells, including 35 DFF_X1 flip-flops.
  The earlier 333-cell count does not match the current synthesis run.
- Final graph: 265 nodes and 564 edges.
- Labels: 35 register endpoints and 18 output endpoints; 53 total.
- Verified register endpoint names match graph flip-flops, and all
  18 output ports resolve to one driver each.
- Verified the saved graph reloads correctly.
- At a 2 ns clock period, exported slack ranges from 0.8989 to 1.516 ns.
- OpenSTA now exits automatically; the pipeline uses the project's
  virtual-environment Python directly.

Step 5 remains in progress:
- Validate parser compatibility and automate the remaining designs.
- Add model features and preserve timing constraints with each dataset.
- Handle FIFO's two-clock constraints separately.

Next milestone: UART parser validation and pipeline run.