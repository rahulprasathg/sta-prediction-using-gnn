# GNN validation-based training-duration results

Automated experiment started 2026-10-30. Baseline commit: c88ac56.

All 39 new refits were audited against the same 19,686 endpoint labels.
Each epoch count was selected using three inner whole-design folds,
with eight training and four validation designs per inner fold.
Outer-held-out labels were excluded from epoch selection.

| Model | Macro MAE (ns) | Pooled MAE (ns) | Pooled RMSE (ns) |
|---|---:|---:|---:|
| gnn_v1 | 0.193831 +/- 0.023491 | 0.375447 +/- 0.143253 | 0.443860 +/- 0.163484 |
| gnn_v2 | 0.191321 +/- 0.024241 | 0.366367 +/- 0.131992 | 0.437230 +/- 0.151414 |
| xgboost | 0.134805 | 0.151010 | 0.255179 |

GNN values are mean +/- sample SD over seeds 42, 43 and 44.
The fixed XGBoost baseline was reused; its repeated rows are not independent runs.

## Selected epochs

- aes: 400
- dynamic_node: 800
- ethmac: 400
- fifo: 100
- gcd: 400
- jpeg: 100
- s298: 100
- s344: 800
- s386: 800
- s400: 800
- s510: 800
- spi: 800
- uart: 800

## Interpretation

- macro_mae_ns: v2 minus v1 = -0.002510 ns (negative is better).
- pooled_mae_ns: v2 minus v1 = -0.009080 ns (negative is better).
- pooled_rmse_ns: v2 minus v1 = -0.006630 ns (negative is better).

## Limits and reproducibility

- Results remain exploratory because previous outer-design results were inspected.
- Architecture, target, learning rate and endpoint weighting were held fixed.
- Selection used seed 42; all three refit seeds are reported without best-seed selection.
- Training tensors were cached on GPU; runtime is not directly comparable to v1.
- No new inference-speed or violation-detection claim is made.
- CUDA deterministic algorithms were not enforced.
- Protocol: docs/GNN_VALIDATION_V2.md.
- Artifacts: results/gnn_validated_v2/.
- Reproduce with scripts/train_gnn_validated.py and scripts/summarize_gnn_validated.py.
- Existing v1 and XGBoost results were preserved.
