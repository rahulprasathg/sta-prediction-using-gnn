# Completed endpoint-feature skip evaluation

All 39 runs completed (13 designs x seeds 42/43/44). All 156 fold artifact hashes verified and every fold reports saved-checkpoint replay passed.

Mean across seeds (sample SD):

| Model | Macro MAE ns | Pooled MAE ns | Pooled RMSE ns | Within +/-0.1 ns % |
|---|---:|---:|---:|---:|
| Feature skip | 0.151493 (0.011046) | 0.221995 (0.049187) | 0.287462 (0.023228) | 29.007 (23.880) |
| Standardized GNN | 0.159622 (0.014964) | 0.227384 (0.036078) | 0.293913 (0.015863) | 28.193 (21.279) |
| Original GNN | 0.193831 (0.023491) | 0.375447 (0.143253) | 0.443860 (0.163484) | 15.881 (6.013) |
| XGBoost | 0.134805 | 0.151010 | 0.255179 | 60.693 |

Feature skip reduces mean pooled MAE about 2.37% relative to the standardized GNN and improves tolerance rate by only 0.81 percentage points. This is a modest average gain, with large seed variability; it does not establish robust superiority or near-perfect accuracy. XGBoost remains stronger overall. No best seed was selected. XGBoost is the same baseline reused across seeds, not independent retraining.

See results/gnn_skip_v1/all_models_summary.json for all per-seed results and sample variability, fold_comparison.csv for individual designs, and seed directories for models/preprocessing/predictions/history/metrics/hashes.

Exploratory previously inspected holdouts; no held-out early stopping or tuning during the fixed sweep. Train-only feature/target scaling. No timing violations in labels. Original GNN was GPU-trained, candidates CPU-trained. Initial pilot and protocol rationale remain in GNN_SKIP_EXPERIMENT.md. The nine tests passed before launch. No PR merge or automatic model replacement.
