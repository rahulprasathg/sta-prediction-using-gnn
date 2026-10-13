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

Next milestone at that point: UART parser validation and pipeline run (completed below).

## Update — 2026-10-09: UART pipeline and independent validation

- Ran UART with the updated flattened synthesis flow at a 2 ns clock.
- Confirmed UART uses uart.v, uart_rx.v, and uart_tx.v (the earlier single-file note was inaccurate).
- Fixed parse_aliases to expand whole-bus assignments bit-by-bit, preserving
  declared bit order and escaped identifiers. The previous parser lost the
  connection from m_axis_tdata to the receiver register bus.
- Added six regression tests covering escaped bus aliases, ascending ranges,
  concatenations, slices, constants, and rejected unsupported assignments.
- UART: 469 cells (79 DFF_X1), 484 graph nodes, 1,007 edges.
- All 94 endpoints labeled: 79 registers and 15 output bits.
- Setup/max slack range: +0.8953 to +1.519 ns; WNS/TNS both zero.
- Independently compared the complete graph with Yosys JSON connectivity,
  using Liberty-derived pin directions: exact node/edge match.
- Verified every expected endpoint is labeled once, all output bits have one
  driver, no isolated nodes, and no combinational cycles after cutting flop outputs.
- Verified all 735 cell/output edge occurrences in exported OpenSTA data paths.
- GCD regression: graph nodes, edges, node attributes and labels unchanged
  (265 nodes, 564 edges, 53 endpoints); independent connectivity and 818
  OpenSTA data-path edge checks passed.
- UART artifacts: endpoint_checks.json, endpoint_labels.csv,
  labeled_graph.json, validation_summary.json alongside constraints and logs.
- Existing Yosys library warnings concern unsupported scan-flop expressions
  and ABC library characteristics; the mapped UART uses DFF_X1 only.

Step 5 remains in progress. Next: audit and validate SPI, then the remaining
designs; add model features and constraint metadata before ML. FIFO still
requires a separate two-clock flow. No XGBoost or GNN training has started.


## Update — 2026-10-09: SPI pipeline and independent validation

- Ran SPI through the existing flattened synthesis, OpenSTA, and dataset flow
  at its existing 2 ns clock, with 0.4 ns input and output delays.
- No additional parser changes were required after the UART bus-alias fix.
- Mapped netlist: 93 cells, including 25 DFF_X1 registers.
- Graph: 103 nodes and 189 edges; all 35 endpoints labeled (25 registers,
  10 output bits). Setup/max slack: +1.452 to +1.853 ns; WNS/TNS zero.
- Independently matched every graph node and edge against Yosys JSON
  connectivity using Liberty-derived cell pin directions.
- Verified complete endpoint coverage, exactly one driver per output bit,
  no isolated nodes, no unexplained undriven nets, and no combinational cycles
  after cutting register outputs.
- Verified all 46 cell/output edge occurrences in exported OpenSTA data paths,
  saved label values, finite slacks, and required-minus-arrival consistency.
- Saved designs/spi/endpoint_checks.json, endpoint_labels.csv,
  labeled_graph.json, and validation_summary.json.

Validated designs: GCD, UART, SPI. Step 5 remains in progress.
Next: audit dynamic_node and validate its pipeline with its existing constraints.
Remaining designs also include AES, JPEG, ethmac, and the dual-clock FIFO.
Model features, constraint metadata, and cross-design dataset preparation are
still required before XGBoost/GNN training.


## Update — 2026-10-10: dynamic_node pipeline and independent validation

- Ran dynamic_node_top_wrap through flattened synthesis and endpoint dataset
  generation at the existing 2 ns clock and 0.4 ns input/output delays.
- No additional parser changes were needed. All 9,902 cells use supported
  output pins; all 2,257 registers are DFF_X1.
- Graph: 10,233 nodes, 22,620 edges. All 2,588 endpoints have labels:
  2,257 registers and 331 output bits.
- Setup/max endpoint slack: -1.825 to +1.563 ns; reported WNS -1.83 ns,
  TNS -622.66 ns. Earlier timing figures predate this flattened run.
- Exact node/edge match against independent Yosys JSON connectivity using
  Liberty pin directions; complete endpoint coverage and one driver per output.
- No isolated nodes, unexplained undriven nets, or combinational cycles after
  cutting register outputs. Checked 14,457 exported STA path edge occurrences,
  finite labels, and required-minus-arrival consistency.
- Saved endpoint_checks.json, endpoint_labels.csv, labeled_graph.json and
  validation_summary.json in designs/dynamic_node; saved the repeatable
  validator as scripts/validate_dynamic_node.py.

Completed dataset validation: GCD, UART, SPI, dynamic_node. Next: AES.
Step 5 remains in progress; JPEG, ethmac and dual-clock FIFO also remain.
Numerical model features, constraint metadata and cross-design dataset splits
are still required before model training. Changes have not been committed/pushed.

## Update — 2026-10-12: All eight designs validated

Completed graph and endpoint-label validation for GCD, UART, SPI,
dynamic_node, AES, JPEG, Ethernet MAC, and FIFO.

| Design | Nodes | Edges | Labeled endpoints |
|--------|------:|------:|------------------:|
| AES | 10977 | 28951 | 691 |
| JPEG | 61848 | 138350 | 4403 |
| Ethernet MAC | 36909 | 82770 | 10629 |
| FIFO | 3784 | 7721 | 1094 |

- Added decimal-constant parsing and a regression test; all seven tests passed.
- Preserved constant outputs as unlabeled output nodes.
- Excluded asynchronous set/reset checks from data-slack targets.
- Verified graph connectivity independently against Yosys and checked
  exported OpenSTA data-path connections.
- JPEG: one constant output and 66 asynchronous checks excluded.
- Ethernet MAC: two constant outputs and 28 verified cross-clock register
  exclusions. Clocks: WB 25 ns, TX/RX 40 ns, mutually asynchronous.
  Management I/O uses simplified core-level timing assumptions.
- FIFO: fully flattened, with asynchronous 4 ns read/write clocks and
  12 verified cross-clock register exclusions. Read-output timing is
  relative to rclk; write-clock-to-read-output paths are excluded.
- Ethernet MAC and FIFO external reset timing is excluded.

Step 5 remains in progress: numerical features, constraint metadata,
and cross-design dataset preparation are still required.
XGBoost and GNN training have not started.

## 2026-10-13 — Five ISCAS’89 designs validated

Source: https://github.com/bluesceada/iscas89_hl_verilog
Files: ISCAS89/{s298,s344,s386,s400,s510}.v

All five use top module <design>_bench, rising-edge blif_clk_net
at 2 ns, and active-high asynchronous blif_reset_net.
Input/output delays are 0.4 ns under the current pipeline constraints.

| Design | Nodes | Edges | Register/output labels | Slack range (ns) | Async checks excluded |
|--------|------:|------:|------------------------|------------------|----------------------:|
| s298 | 95 | 179 | 14 / 6 | +1.474 to +1.604 | 14 |
| s344 | 107 | 192 | 15 / 11 | +1.387 to +1.541 | 15 |
| s386 | 104 | 225 | 6 / 7 | +1.047 to +1.463 | 6 |
| s400 | 131 | 247 | 21 / 6 | +1.449 to +1.541 | 21 |
| s510 | 149 | 368 | 6 / 7 | +1.250 to +1.658 | 6 |

- Independent Yosys connectivity, endpoint coverage, slack consistency,
  exported data-path edges, and combinational acyclicity checks passed.
- Asynchronous reset checks were excluded from data-slack labels.
- No constant outputs or isolated nodes were found in these five designs.
- s400 CLR remains a timed functional input.
- Existing constant-output handling and verified cross-clock exclusions
  for earlier designs remain unchanged.
- Total validated designs: 13. Generated datasets remain are included in version control.
- Numerical features, constraint metadata, and cross-design dataset
  preparation remain pending.