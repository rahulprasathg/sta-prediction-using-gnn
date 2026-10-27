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

  ## 2026-10-16 — XGBoost v3 exploratory baseline

### Dataset and features
- Prepared 19,686 labeled endpoints across 13 validated designs.
- Added structural features, endpoint clock periods, and configured I/O delays.
- Added two-hop upstream cell counts and full-upstream maximum fan-out,
  stopping at launch-register boundaries.
- Feature checks covered known logic depths, register boundaries,
  reset-pin exclusion, and upstream fan-out propagation.
- Joined features only to validated endpoint labels; unlabeled nodes remain excluded.
- Current table: data/ml/endpoints_v3.csv.
- Slack is the target, not an input. Design IDs, node names, and clock
  names are excluded from model inputs.
- Constraint metadata reflects the inspected SDC configurations and must
  be updated if those constraints change.

### Training and evaluation
- Local NVIDIA RTX 4050 GPU training verified with XGBoost 3.4.1.
- V3 uses 300 trees, depth 4, learning rate 0.05, and equal endpoint weights.
- Completed 13 leave-one-design-out runs, fitting preprocessing only on
  each fold's training designs.
- V3 reduced MAE relative to v2 on 12 of 13 designs; JPEG did not improve.
- GCD and JPEG informed development. Results are exploratory, not an
  untouched final evaluation.

| Design | V3 MAE (ns) | Detected / actual violations |
|--------|------------:|----------------------------:|
| gcd | 1.0573 | 0 / 0 |
| uart | 0.7872 | 0 / 0 |
| spi | 0.3946 | 0 / 0 |
| dynamic_node | 0.6500 | 344 / 489 |
| aes | 0.5164 | 152 / 172 |
| jpeg | 7.8181 | 35 / 637 |
| ethmac | 14.7227 | 0 / 0 |
| fifo | 1.9456 | 32 / 32 |
| s298 | 0.1592 | 0 / 0 |
| s344 | 0.5059 | 0 / 0 |
| s386 | 0.1899 | 0 / 0 |
| s400 | 0.3299 | 0 / 0 |
| s510 | 0.5489 | 0 / 0 |

Zero actual violations means recall is undefined, not perfect.
False alarms are recorded in results/xgboost_v3/comparison_v2_v3.csv.

### Limitations and remaining work
- JPEG misses 602 of 637 violations; Ethernet MAC MAE remains high.
- Holding out these designs leaves substantial timing/constraint coverage gaps.
- Full-upstream fan-out is a structural proxy, not electrical capacitance
  or identification of the worst timing path.
- Current labels include negative slack in AES, JPEG, dynamic_node, and FIFO;
  older passing-status notes do not describe the current complete label sets.
- V3 is frozen as the first working baseline, not a timing-signoff substitute.
- Step 6 remains in progress: plots, inference timing, reproducibility
  records, and the documentation/Git handoff remain.
- GNN training has not started.

### 2026-10-16 — Baseline plots and inference benchmark

- Generated and visually reviewed the v2/v3 MAE comparison and
  per-design actual-versus-predicted plots.
- Recorded installed package versions in requirements-ml-lock.txt;
  pip check reported no broken requirements.
- Benchmarked all 13 saved v3 models on the local RTX 4050:
  5 warm-up runs and 30 measured runs per design.
- Median batch times ranged from 6.270 to 22.254 ms.
  JPEG: 13.321 ms for 4,403 endpoints.
  Ethernet MAC: 22.254 ms for 10,629 endpoints.
- Timing includes feature encoding, fresh DMatrix construction, and
  prediction returned to host memory. It excludes file reading,
  model loading, and netlist feature extraction.
- Reloaded-model predictions matched the saved predictions within
  the benchmark's numerical tolerance.
- Results: results/xgboost_v3/inference_benchmark.csv.
- No end-to-end speedup over OpenSTA has been established.
- Total validated designs: 13. Generated datasets are included in version control.
  are complete; final repository review and commit/push remain.
- Accuracy limitations remain, particularly JPEG and Ethernet MAC.
  GNN training has not started.

## 2026-10-24 — Repaired-candidate validation complete

- Accepted all 13 repaired-design checkpoints under the benchmark_v1 experimental profile. This completes the repaired-candidate validation stage, not all of Step 6.
- JPEG formal equivalence completed with exit status 0: 216,300 proof points proven, zero unproven. The final induction pass proved the remaining 7,988 points. Proof runtime was 46 minutes 1 second.
- JPEG preserves all 4,403 labeled endpoint identities without duplicates and has no reported post-repair capacitance/slew violations. Its graph contains 62,324 nodes and 142,895 edges.
- ETHMAC preserves 10,629 labeled endpoints; its accepted formal proof contains 150,913 proven points. Its graph contains 37,575 nodes and 85,524 edges.
- Corrected exports restore the original constant-zero outputs JPEG amp[11] and ETHMAC m_wb_adr_o[0:1]. Original exports remain preserved; corrected candidates are the formally validated sources.
- Final manifest: data/repaired_v1/manifest.json. It records 13 designs, 19,686 labeled endpoints, no withheld designs, source paths and hashes. Final JPEG/ETHMAC graph checks passed endpoint matching, finite slack, edge-reference integrity and combinational acyclicity after cutting register outputs.
- Evidence: results/electrical_repair/automated_v1/jpeg/equivalence_checkpointed.log, equivalence_checkpointed.exitcode, proof_resources.txt and constant_fixed/validation.json; corresponding ETHMAC evidence is in its constant_fixed/validation.json and equivalence_constant_fixed.log.
- JPEG required an additional temporary 8 GiB swap file. The proof completed; the temporary swap was subsequently disabled and removed. No persistent boot configuration was changed.

### Validation scope and remaining work

- Formal acceptance uses corresponding-state relations with explicit clock/reset modeling and the documented negative hold-time assumption for asynchronous-reset release coincident with a clock edge. It does not establish equivalence from independently arbitrary initial states.
- Timing uses the typical Nangate45 corner, ideal clocks, placement-estimated parasitics and documented experimental interface assumptions. Existing reset/cross-clock exclusions remain in force; unspecified minimum I/O budgets prevent a full hold-signoff claim. This is not routed, multi-corner physical signoff.
- Original datasets and exploratory XGBoost results remain preserved. The repaired graph JSONs are ready; feature tables and XGBoost training/evaluation must still be regenerated from the repaired sources. No repaired-dataset accuracy result is claimed yet.
- Documentation and generated repair artifacts still require repository review, commit and push. GNN training has not started.

## 2026-10-25 — Repaired XGBoost baseline evaluated

- Generated 19,686 repaired endpoint feature rows across 13 designs.
- Added resized-register and BUF/CLKBUF support; register-boundary,
  reset/clock exclusion and buffered-clock mapping checks passed.
- Completed 13 exploratory whole-design holdouts on the local RTX 4050.
  Preprocessing was fitted only on each fold's training designs.
- All-design macro MAE: 1.927688 ns.
  Pooled MAE: 9.952611 ns; pooled RMSE: 12.128882 ns.
- Excluding GCD/JPEG development cases: macro MAE 1.721509 ns;
  pooled MAE 11.137126 ns.
- Significant errors remain: JPEG 5.973361 ns, ETHMAC 15.706713 ns,
  FIFO 1.792695 ns. These designs show systematic underprediction.
- All actual and predicted slacks are nonnegative. False alarms: zero.
  Violation recall is undefined; violation detection is not validated.
- Median GPU batch inference: 3.272–12.718 ms, including encoding,
  fresh DMatrix construction and prediction returned to host.
  Feature extraction and model loading are excluded.
  No end-to-end speedup over OpenSTA is established.
- Saved-model prediction checks passed. Evaluation's metric comparison
  tolerance was adjusted for a small CSV round-trip numerical difference.
- Plots visually reviewed. Original-v3 versus repaired errors use different
  targets and do not establish a controlled model improvement.
- Results: results/xgboost_repaired_v1/.
  Dataset: data/repaired_v1/endpoints.csv.
- Step 6 experimental baseline work is complete; documentation/code review
  and commit/push remain. Accuracy limitations remain open.
  GNN training has not started.

## 2026-10-26 — Residual baseline and exploratory ablations

- Retained the residual XGBoost baseline; no netlists or STA labels were changed by these experiments.
- ETHMAC baseline: MAE 0.1313 ns, p95 absolute error 0.8472 ns, maximum absolute error 1.0759 ns.
- Removing endpoint cell_type gave MAE 0.1339 ns, p95 0.8457 ns, maximum 0.9487 ns; no material overall improvement.
- Removing the known output-delay offset from the target reduced ETHMAC Wishbone output MAE from 0.6430 to 0.0328 ns and transmit output MAE from 0.6815 to 0.0729 ns.
- The output-offset experiment worsened overall ETHMAC MAE to 0.1342 ns while improving RMSE from 0.2735 to 0.2692 ns; register performance was mixed.
- Saved both exploratory variants without selecting models separately for individual held-out designs.
- Deferred the proposed separate register/output training experiment and chose to proceed toward the GNN comparison.
- Residual baseline results are exploratory, with remaining tail errors and no violation-detection evidence from the all-positive repaired labels.

## 2026-10-27 — Repaired GNN comparison completed

### Dataset and protocol
- Prepared 13 repaired graphs with all 19,686 validated endpoint targets.
- Verified dataset hashes, endpoint identities, feature consistency,
  data-edge connectivity and combinational acyclicity after register cuts.
- Trained directed GraphSAGE with three layers of width 64.
- Register messages use initial structural embeddings to prevent received
  input-cone embeddings from propagating through launch registers.
- GPU tests verified register-boundary behavior and finite gradients.
- Predicted clock_period_ns - slack_ns and reconstructed endpoint slack.
- Completed 13 whole-design holdouts for each of seeds 42, 43 and 44:
  39 runs, each with 200 epochs and equal endpoint weighting.
- Encoding and scaling were fitted only on training designs.
- Used the local RTX 4050 with PyTorch 2.9.1+cu128 and PyG 2.8.1.
- All saved-model prediction checks passed. All 39 prediction files
  matched the repaired endpoint labels.

### Accuracy
GNN values below are mean +/- sample standard deviation across three seeds.

| Metric | GNN (ns) | Residual XGBoost (ns) |
|--------|----------|----------------------|
| Macro MAE | 0.193831 +/- 0.023491 | 0.134805 |
| Pooled MAE | 0.375447 +/- 0.143253 | 0.151010 |
| Pooled RMSE | 0.443860 +/- 0.163484 | 0.255179 |

- Residual XGBoost remains the stronger overall model.
- GNN achieved lower mean MAE on s344 and s510 only.
- ETHMAC GNN MAE varied substantially across seeds:
  mean 0.473048 ns, sample SD 0.267158 ns.
- The XGBoost comparison reuses the same fixed baseline for every GNN seed;
  those repeated baseline rows are not independent training runs.
- No best-seed selection was used.
- Results remain exploratory because earlier holdout inspection informed
  development. Repaired labels contain no violations, so violation recall
  remains unassessed.

### Inference benchmark
- Benchmarked 13 residual XGBoost models and all 39 GNN models:
  five warm-ups and 30 measured repetitions per model.
- Every measured prediction matched its saved result within tolerance.
- Timings include preprocessing, input packing, device transfers,
  prediction returned to host and residual-to-slack reconstruction.
- File reading, model loading, netlist feature extraction and data-edge
  extraction are excluded.
- XGBoost was faster on AES, dynamic_node, ETHMAC, FIFO and JPEG.
  GNN was faster on the other eight designs in this benchmark run.
- Preprocessing and graph packing contributed substantially to GNN latency.
- Measurements used a fixed execution order in one benchmark session;
  small timing differences should not be treated as universal speed rankings.
- No model-only latency or end-to-end OpenSTA speedup is established.

### Artifacts and limitations
- Inputs: data/gnn_repaired_v1/.
- Models and predictions: results/gnn_repaired_v1/seed_{42,43,44}/.
- Accuracy and timing tables: results/gnn_repaired_v1/comparison/.
- Protocol: docs/GNN_COMPARISON_PROTOCOL.md.
- Seed-42 GCD and AES reports were recovered after report-writing errors.
  Saved predictions were reproduced from their checkpoints; original
  training time and peak training memory remain unavailable.
- Seeds were fixed, but deterministic CUDA algorithms were not enforced.
- Existing typical-corner, ideal-clock, placement-RC and formal
  corresponding-state/reset assumptions remain unchanged.
- pip check passed. Final artifact review, environment snapshot,
  commit and push remain pending.