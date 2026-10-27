# PROGRESS.md

**Project:** Timing Slack Prediction in VLSI Circuits Using Graph Neural Networks
**Course:** PROJECT WORK 1 [23EC6PWPJ1], BMS College of Engineering, Bengaluru (AY 2026-27)
**Team:** Nikhil C (1BM23EC167), Parmeet Singh Randhawa (1BM23EC178), Rahul Prasath G (1BM23EC202)
**Guide:** Dr Madhusudhan KN, Associate Professor, Dept. of ECE
**Duration:** 12 weeks
**Repo:** https://github.com/rahulprasathg/sta-prediction-using-gnn.git (branch `main`)
**Last updated:** 2026-10-10

---

## 1. Project in one paragraph

Full STA is the gold standard for timing signoff but is slow on large designs, which hurts early design-space exploration. This project trains a GNN to predict **per-endpoint timing slack** directly from a synthesized gate-level netlist, as a fast approximate proxy for STA (not a replacement for signoff). OpenSTA is used only to produce ground-truth labels. The GNN is benchmarked against a tabular **XGBoost** baseline on accuracy (MAE, pass/fail classification) and inference speed vs full STA.

**Pipeline:**
`RTL (Verilog) -> Yosys -> gate-level netlist -> OpenSTA (ground-truth slack)`
`netlist -> graph parser (NetworkX) -> features -> XGBoost baseline + GNN (PyTorch Geometric) -> compare vs STA`

---

## 2. Status at a glance

| Step | Task | Status |
|------|------|--------|
| 1 | Toolchain validation | DONE |
| 2 | RTL design selection (8 designs) | DONE |
| 3 | Manual end-to-end trace of one design (`gcd`) | DONE |
| 4 | Graph parser construction + visual validation | DONE |
| 5 | Pipeline automation across all 8 designs | **NEXT / IN PROGRESS** |
| 6 | XGBoost baseline | Not started |
| 7 | GNN (PyTorch Geometric; start with GCN or GraphSAGE) | Not started |

The roadmap is deliberately linear and gated: each step is validated before the next begins.

---

## 3. Environment and tooling

- **OS:** WSL2 Ubuntu, user `rahul`; **editor:** VS Code with WSL extension
- **Synthesis:** Yosys 0.33
- **STA:** OpenSTA 3.1.0 at `/home/rahul/OpenSTA/build/sta`
- **PDK:** Nangate45 only (multi-PDK generalization is a possible later extension, out of current scope)
  - Typical-corner lib: `/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib`
- **RTL source:** OpenROAD-flow-scripts (ORFS) `flow/designs/`, cherry-picking RTL/SDC files directly (not the full Docker flow)
- **Project dir:** `~/fyp/` (git initialized, identity configured, remote linked to GitHub)
- **Docs:** `~/fyp/docs/PROGRESS.md`, `~/fyp/docs/DAILY_LOG.md`
- **Automation script:** `~/fyp/scripts/run_design.sh`
  - Does synth -> stat -> SDC -> STA in one command
  - Args: design folder, top module, clock period
  - **Single-clock designs only**
  - Some designs need extras: custom clock port (`ethmac` uses `wb_clk_i`), extra include paths (`jpeg` needs `-I. -Iinclude` on the `read_verilog` line)
- **Planned ML stack:** NetworkX (graphs), PyTorch Geometric (GNN), XGBoost / scikit-learn (baseline), pandas + matplotlib (analysis). Compute: Colab / Kaggle / local GPU.

---

## 4. Completed work

### Step 1: Toolchain validation
- RTL -> Yosys synthesis -> gate-level netlist -> OpenSTA timing report confirmed working end to end.
- A 4-bit counter was mapped to Nangate45 cells and produced real slack values under a 2 ns clock constraint.
- VS Code connected to WSL2 via the WSL extension; git identity configured.
- An accidentally nested OpenROAD-flow-scripts clone was cleaned up.

### Step 2: RTL design selection (complete, 8 designs)
Coverage: combinational vs sequential-heavy, arithmetic vs FSM/control-heavy, varying pipeline depth, single- vs dual-clock.

| Design | Top module | Size / source | Run at | Result |
|--------|-----------|---------------|--------|--------|
| `gcd` | (ORFS gcd) | 333 cells | n/a (used for manual trace) | Used for Step 3 and Step 4 validation |
| `aes` | `aes_cipher_top` | 10,830 cells | 0.82 ns (ORFS default) | WNS -0.71, TNS -177.43 (violating) |
| | | | 1.55 ns | Fully passing |
| `dynamic_node` | `dynamic_node_top_wrap` | Single auto-generated pickled-netlist source file | 2.0 ns | WNS -2.34, TNS -720.99 (violating); confirmed `run_design.sh` works on a new design with no manual file writing |
| `jpeg` | `jpeg_encoder` | 13 plain-Verilog files; needs `-I. -Iinclude` for `dct_cos_table.v` | 1.0 ns | WNS -8.17, TNS -19467.35 (violating) |
| | | | 10 ns | Fully passing |
| `uart` | `uart` | 3 RTL files, 469 flattened cells | 2 ns | MET, minimum endpoint slack +0.8953 ns |
| `spi` | `spi` | Single file, 93 flattened cells | 2 ns | MET, minimum endpoint slack +1.452 ns |
| `ethmac` | `eth_top` | 27 plain-Verilog files, ~12,270 lines (largest design); clock port `wb_clk_i` | 5 ns | WNS -14.68, TNS -2018.78 (violating) |
| | | | 25 ns | MET, slack +5.32 ns |
| `fifo` | `fifo` | Async FIFO, dual-clock (`wclk`/`rclk`), gray-code synchronizers, 7 files; 3,205 cells | 4 ns on both clocks | WNS 0.00, TNS 0.00 (passing) |

Notes:
- `fifo` was **hand-synthesized** (not via `run_design.sh`) with a manual two-clock SDC using `set_clock_groups -asynchronous`.
- Clock periods are deliberately varied per design (loosened until timing passes) so the dataset contains both violating and passing slack.

**Designs dropped:**
- `riscv32i` (single-cycle RISC-V core): its `dmem.v` instantiates a `fakeram7_256x32` RAM macro.
- `swerv`, `tinyRocket`, `bp_quad` and similar multicore/RISC-V designs: depend on fakeram LEF/LIB macros not yet wired into the toolchain. Skipped for now.

### Step 3: Manual end-to-end trace (`gcd`)
- Completed in a separate conversation.

### Step 4: Graph parser
- Completed in a separate conversation.
- Produces a gate-level graph with **gates and flip-flops as distinct node types**.
- Visually validated by overlaying the actual OpenSTA worst-slack critical path on the full connectivity graph for `gcd`.

---

## 5. Key decisions

- **Prediction target:** per-endpoint slack, as node regression in PyTorch Geometric (consistent with the literature; preferred over per-path slack).
- **Validate before automating:** one design is traced manually before any automation, to avoid propagating silent errors.
- **Baseline before GNN:** XGBoost first, so the GNN has a meaningful comparison point.
- **RTL source:** pre-validated ORFS designs, to avoid unrelated synthesis debugging.
- **PDK:** Nangate45 only for now.
- **GNN starting point:** a simple GCN or GraphSAGE architecture.

**Deviation from the synopsis (worth stating in the report):** the synopsis mentions OpenCores / ISPD designs and SkyWater 130nm in places; the implementation uses ORFS designs on Nangate45.

---

## 6. Technical notes

- **CUDD build:** right after cloning, run `find . -exec touch {} +` before `./configure` to reset timestamps; otherwise `aclocal-1.14` errors appear on modern systems.
- **Planned node features** (beyond gate type, fan-in/fan-out, logic depth): cell intrinsic delay and drive strength (from Liberty), output pin capacitance, fanout branch count per net, depth-from-output (complement to depth-from-input).
- **Pitfalls hit so far:** pasting file content into the terminal as commands; treating placeholder paths as real paths; git identity not configured; tools not on `$PATH`.

---

## 7. Next steps

1. **Step 5: pipeline automation across all 8 designs** (current focus): one repeatable flow producing netlist, STA slack labels, and graph + features per design.
   - Note: `fifo` is dual-clock and needs special handling since `run_design.sh` is single-clock only.
2. **Step 6:** XGBoost baseline on flattened per-endpoint features.
3. **Step 7:** GNN in PyTorch Geometric (GCN or GraphSAGE first).
4. Evaluation: MAE, pass/fail classification, inference time vs full STA.
5. Report writing and presentation.

---

## 8. Reference timeline (from synopsis)

| Weeks | Plan |
|-------|------|
| 1-2 | Tool setup, collect RTL, generate netlists + labels; literature review |
| 3-4 | Feature extraction, build graph representations |
| 5-7 | XGBoost baseline + GNN development |
| 8-9 | Training, validation, hyperparameter tuning |
| 10 | Evaluation: accuracy vs speed against STA |
| 11 | Report writing |
| 12 | Buffer, presentation prep |

---

## 9. Literature (from synopsis)

1. Guo et al., "A Timing Engine Inspired GNN Model for Pre-Routing Slack Prediction," DAC 2022
2. Rao, "Explainable ML Framework for RTL Timing Prediction," Research Square, Jan 2026
3. Zhao et al., "ML-Based Multi-Corner Timing Prediction for Faster Timing Closure," MDPI Electronics, May 2022
4. He et al., "Accurate Timing Prediction at Placement Stage with Look-Ahead RC Network," DAC 2022
5. Li et al., "Pre-Routing Slack Prediction Based on Graph Attention Network," MDPI Automation, May 2025
6. Bodhe et al., "E2ESlack: An End-to-End Graph-Based Framework for Pre-Routing Slack Prediction," arXiv:2501.07564, Jan 2025

## Validated dataset update — 2026-10-09

GCD, UART, SPI, and dynamic_node now complete synthesis -> OpenSTA endpoint export -> labeled graph.

| Design | Cells | Graph nodes | Graph edges | Register/output labels | Slack range (ns) |
|--------|-------|-------------|-------------|------------------------|------------------|
| gcd | 247 | 265 | 564 | 35 / 18 | +0.8989 to +1.516 |
| uart | 469 | 484 | 1007 | 79 / 15 | +0.8953 to +1.519 |
| spi | 93 | 103 | 189 | 25 / 10 | +1.452 to +1.853 |
| dynamic_node | 9902 | 10233 | 22620 | 2257 / 331 | -1.825 to +1.563 |

All four graphs match independent Yosys connectivity; endpoint coverage and all
exported OpenSTA data-path connections were checked. UART required bit-level
bus-alias expansion in the parser. The earlier GCD count of 333 cells and
UART single-file description refer to outdated notes.

Next design: AES. Other designs still require compatibility checks; features,
constraint metadata, and cross-design dataset preparation remain unfinished.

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
- Total validated designs: 13. Generated datasets included in version control.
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

## 2026-10-26 — Residual XGBoost baseline selected

- Selected `results/xgboost_residual_v1/` as the baseline for the forthcoming GNN comparison.
- Target: clock_period_ns - slack_ns; reconstruct predicted slack using the known endpoint clock period. This residual is not physical path delay.
- Used whole-design holdouts, training-only preprocessing, and local CUDA training.
- Repaired dataset SHA-256: `7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c`.
- JPEG MAE: 0.2201 ns; ETHMAC: 0.1313 ns; FIFO: 0.0825 ns.
- Remaining limitations include ETHMAC maximum error of 1.0759 ns and systematic output slack overestimation.
- Preserved endpoint-cell-type removal and output-delay-offset experiments separately. Neither replaces the selected baseline.
- Separate register/output models were proposed but not validated; that experiment is deferred.
- Results remain exploratory because inspected holdout results informed development. They are not an untouched final test.
- Repaired labels contain no timing violations, so violation-detection recall is unassessed.
- Residual-model inference timing has not yet been benchmarked. No end-to-end STA speedup is established.
- STA scope remains typical-corner, ideal-clock, placement-RC analysis under documented formal corresponding-state/reset assumptions; this is not physical signoff.
- Next: prepare the GNN using the same accepted dataset and a documented comparison protocol.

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