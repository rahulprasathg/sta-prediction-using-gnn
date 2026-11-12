# Six-circuit timing-slack validation

Frozen physics-assisted XGBoost and a 39-checkpoint GraphSAGE ensemble were evaluated on 12,052 eligible endpoints. The four external designs were predicted before OpenSTA reference extraction. Divider/CORDIC reuse the earlier XGBoost evaluation; their GNN comparison is retrospective.

| Model | MAE (ns) | RMSE (ns) | Within 0.1 ns | Violation recall | Precision |
|---|---:|---:|---:|---:|---:|
| XGBoost | 0.075791 | 0.112090 | 65.283770% | 98.9325% | 100% |
| GNN ensemble | 0.366182 | 0.568386 | 31.870229% | 93.0161% | 96.6899% |

XGBoost missed 59 violations with zero false alarms; GNN missed 386 with 176 false alarms. Positive class means slack < 0 ns. Undefined precision/recall is reported as null/blank, not perfect accuracy.

## Results and images

- [Full summary](joint_scoring_v1/summary.json)
- [Per-circuit metrics](joint_scoring_v1/metrics_per_circuit.csv)
- [Pooled metrics](joint_scoring_v1/metrics_pooled.csv)
- [Equal-circuit macro metrics](joint_scoring_v1/metrics_macro.csv)
- [Endpoint predictions and references](joint_scoring_v1/endpoint_results.csv)
- [Confusion matrix counts](joint_scoring_v1/confusion_matrices.csv)
- [Supplementary tolerance comparison](supplementary_tolerances_v1.csv)
- [Scoring provenance](joint_scoring_v1/scoring_audit.json)

![XGBoost confusion matrices](joint_scoring_v1/confusion_matrices_xgboost.png)

![GNN confusion matrices](joint_scoring_v1/confusion_matrices_gnn_ensemble.png)

![FMA32 error diagnosis](joint_scoring_v1/fma32_error_analysis_v1/prediction_error_diagnostics.png)

## Scope and limitations

Circuit endpoint counts: divider 121; CORDIC 489; FMA32 173; RV32IM 2,457; router 2,350; FFT 6,462. Constant outputs and RV32IM's constant-driven register D are explicitly excluded. Full graph connectivity and register Q launch behavior are retained.

Both methods use Nangate45 with a 2 ns clock, ideal-clock placement-estimated parasitics and fixed constraints. XGBoost includes explicit Liberty/SPEF timing features and is trained on 13 development circuits; each GNN ensemble member is trained on 12 development circuits. This is a pipeline comparison, not an equal-feature algorithm comparison or a demonstrated end-to-end STA speedup. The primary tolerance remains 0.1 ns. Wider 0.5/1 ns bands are post-evaluation supplementary analysis.

Missing constant connections in exported netlists were restored against original netlists and equivalence-proven. FMA32's effective reference/prediction netlist is `fma32/post_repair_constants_v1.v`. Original exports, earlier attempts and supplements are preserved. Prediction, input and method seals remain byte-identical.

## Large evidence artifacts

Large newly added files are losslessly gzip-archived in [artifact_archives_v1](artifact_archives_v1/manifest.json). The manifest records original sizes and SHA256 hashes plus archive-part hashes. Original files remain locally available and ignored by Git; no evidence is discarded. Previously tracked Git LFS files remain under LFS.

After cloning and fetching existing LFS files, restore archived evidence from the repository root:

```bash
python scripts/external_validation/restore_large_artifacts_v1.py
```

Run the same command with existing originals to verify their hashes. Do not rerun training, inference or reference extraction over frozen outputs.
