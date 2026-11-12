# Project progress

## 2026-11-12: six-circuit validation completed

- All six circuits completed preparation and equivalence verification.
- Both models have frozen predictions for 12,052 endpoints; all reference endpoints matched exactly.
- XGBoost pooled MAE: 0.075791 ns; accuracy within 0.1 ns: 65.283770%; violation recall: 98.9325%.
- GNN ensemble pooled MAE: 0.366182 ns; accuracy within 0.1 ns: 31.870229%; violation recall: 93.0161%.
- Regression metrics, confusion matrices, per-endpoint results and FMA32 diagnostic plots are saved.
- Development accuracy (93.817942%) remains separate from external evaluation.
- Physics-only ablation and end-to-end speedup have not been established. No models were retrained or tuned on these validation labels.

See [validation results and provenance](results/external_validation_v1/VALIDATION_RESULTS.md).
