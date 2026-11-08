# Standalone robust-loss GNN

Status: completed all 39 runs. Mean pooled within-100ps accuracy is 46.5762%, a decrease of 3.9944 percentage points relative to path GNN. This candidate is not promoted. See GNN_CYCLE_RESULTS.md and results/gnn_cycle_comparison.json for all metrics, variability and per-design regressions.

The current path-GNN uses squared error. This candidate changes only its training objective to Huber loss with a fixed physical transition of 0.1 ns (100 ps). Its central curvature matches the preceding standardized MSE, while gradients for larger errors are bounded. This can reduce outlier dominance but does not directly maximize within-100ps accuracy and may worsen RMSE or generalization.

The architecture remains entirely neural: width-64, three-layer feature-skip GraphSAGE with two training-scaled register-bounded path proxies. No XGBoost predictions, distillation, blending, or held-out labels enter training.

Fixed full protocol: 13 whole-design holdouts, seeds 42/43/44, 200 epochs, Adam lr=0.001, 4 CPU threads. Keep all seeds and designs; do not choose a best seed. Train-only scaling. Preserve the predecessor source and artifacts. Compare against path GNN, skip GNN, standardized GNN, original GNN, and XGBoost on aligned endpoints.

Report per-seed macro and pooled MAE, RMSE and within-100ps rate, sample variability, percentage-point and relative changes versus both path GNN and skip GNN. The current completed standalone baseline is 29.00707779%; the 65.70% hybrid is a separate tree-dominated method.

Validation: all 13 unit tests passed. New tests verify physical-unit scaling, bounded gradients, and invalid scales. A one-epoch AES seed42 smoke run passed checkpoint replay and six-model prediction alignment. Smoke output is excluded from reported experiment results and publication.

Run after predecessor completes: .venv/Scripts/python.exe scripts/train_gnn_robust.py
Outputs: results/gnn_robust_v1
Log: outputs/gnn-robust-run.log

Every-20-epoch recovery checkpoints and completed-artifact hash verification are inherited from the prior runner. Do not change source during the sweep. Publish completed model, preprocessing, predictions, history, metrics, and hashes; exclude recovery checkpoints, caches, and smoke outputs.

These are exploratory comparisons using repeatedly inspected designs. A gain on this dataset still needs confirmation on new circuits.
