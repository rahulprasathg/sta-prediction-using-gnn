# Correct physics-assisted GNN: six-circuit supplementary evaluation

The earlier external validation used results/gnn_repaired_v1, the older structural GNN. This directory evaluates the newer physics-assisted GNN published on codex/gnn-standardized-cpu, snapshot commit 13b42425d457d32e3f8d35003d79bc0477c92bb5. Its reported 95.511192% development whole-design holdout result is distinct from these external results.

All 39 newer checkpoints reproduced saved development predictions (largest difference below 3e-8 ns) before external inference. No retraining, tuning, calibration, per-circuit selection, or STA rerun. All 39 predictions are averaged equally. Inputs reuse saved graph and eight label-free physical features; coverage is the original 12,052 endpoints. New predictions were saved and sealed before this script read reference labels. Since external outcomes had already been inspected during older-model evaluation, this is explicitly supplementary retrospective evaluation, not a new untouched test.

![Accuracy table](ieee_accuracy_table.png)

## Pooled external results

| Model | Within 0.1 ns | Within 0.2 ns | R-squared | Median absolute error ns | MAE ns | Missed violations | False alarms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Physics GNN ensemble | 84.6830% | 99.3279% | 0.998185 | 0.041256 | 0.051938 | 11 | 0 |
| XGBoost | 65.2838% | 88.6990% | 0.994879 | 0.030222 | 0.075791 | 59 | 0 |

![R-squared and median error](r2_median_comparison.png)

![GNN confusion matrices](physics_gnn_ensemble_confusion_matrices.png)

![XGBoost confusion matrices](xgboost_confusion_matrices.png)

See metrics_per_circuit.csv, metrics_pooled.csv, endpoint_results.csv, method_lock.json, prediction_seal.json and completion_audit.json. The old results remain intact as a structural baseline. R-squared is not tolerance accuracy. All six circuits use the same existing Nangate45 timing flow and OpenSTA references.
