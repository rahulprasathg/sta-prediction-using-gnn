> Current status (2026-11-08): output-offset and balanced evaluations both completed all 39 runs. Output-offset remains best pooled accuracy at52.6753%; balanced scores52.4569% but improves macro accuracy to45.6158%. Both were replayed (39models/156artifact hashes each). See GNN_OUTPUT_OFFSET_RESULTS.md, GNN_DECAY_EXPERIMENT.md and results/gnn_balanced_comparison.json. The older next-candidate wording below is historical. Next fixed candidate is train_gnn_decay.py; full launch awaits process verification.

# Completed standalone GNN comparisons and next experiment

All three follow-ups completed 39 runs each, covering 13 whole-design holdouts and seeds 42/43/44. The analysis replayed all 117 saved models, verified 468 artifact hashes, checked training source hashes and aligned endpoint identities and labels.

| Model | Pooled within 100 ps mean (sample SD) | Pooled MAE ns | Pooled RMSE ns | Macro MAE ns | Macro within 100 ps |
|---|---:|---:|---:|---:|---:|
| Path GNN | 50.5706 (6.1161) | 0.189064 | 0.295815 | 0.167133 | 42.9413 |
| Huber GNN | 46.5762 (7.6023) | 0.196116 | 0.308217 | 0.156238 | 46.9640 |
| Maximum aggregation GNN | 47.4195 (13.0307) | 0.188072 | 0.292890 | 0.171613 | 40.2195 |
| Previous skip GNN | 29.0071 (23.8796) | 0.221995 | 0.287462 | 0.151493 | 45.2339 |
| XGBoost | 60.6929 | 0.151010 | 0.255179 | 0.134805 | 48.4552 |

Path GNN remains the best completed standalone candidate for the primary pooled within-100ps metric. Its increase over the skip GNN is 21.5635 percentage points, or 74.3389% relative. Huber and maximum aggregation regress against path by 3.9944 and 3.1511 percentage points respectively. Path's higher pooled accuracy comes with worse macro MAE, macro accuracy and pooled RMSE than skip, so the improvement is metric-specific. Per-design regressions and all per-seed macro/pooled MAE, RMSE and within-100ps rates plus variability are in results/gnn_cycle_comparison.json.

Reproduce verification with .venv/Scripts/python.exe -B scripts/analyze_gnn_cycle.py. XGBoost repeats refer to one baseline, not independent runs. These are exploratory reused holdouts. Fresh designs are required to confirm generalization.

## Next fixed candidate

Status: full 39-run CPU evaluation started by the user and verified active. All 15 tests passed. A full training epoch over 12 designs and model/preprocessing serialization replay on 691 held-out AES endpoints passed in memory. Smoke accuracy is excluded. Final accuracy remains unmeasured.

The output-offset candidate keeps the path GNN architecture and mean aggregation. It learns clock_period_ns - endpoint_output_delay_ns - slack_ns and reconstructs slack as clock_period_ns - endpoint_output_delay_ns - predicted_residual. The known output-delay constraint is available at inference. Inputs, train-only scalers, endpoint-weighted standardized MSE, Adam 0.001, width 64, three layers and register boundaries follow the path baseline.

This is a single target-representation ablation. No held-out labels set the offset, training schedule, or checkpoints. Fixed schedule: all13 designs, seeds42/43/44,200epochs,4CPUthreads. No best-seed selection. Report against the path GNN and older baselines, including all per-design regressions.

Diagnostic motivation: across all three path-model seeds, output endpoints have mean signed slack error +0.267793 ns and 40.2992% within100ps; registers have -0.004862 ns and 50.9566%. Known output delays range from 0 to 1 ns. Outputs account for 713 of 19,686 endpoints per seed, so correcting output endpoints alone cannot approach the 90% target. This ablation tests whether separating their known constraint also improves learning of the shared residual. The diagnosis does not establish that output delay causes the bias.

Run from the project directory:

    .venv/Scripts/python.exe scripts/train_gnn_output_offset.py

Output: results/gnn_output_offset_v1. The runner verifies completed artifacts and resumes every-20-epoch checkpoints. Successful completion requires all39 runs and the same verification as prior candidates. Accuracy is unmeasured.

