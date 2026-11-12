# Timing slack prediction for VLSI circuits

## Current six-circuit results

Frozen GNN and XGBoost models were evaluated on the same six circuits using existing OpenSTA references. GNN here denotes the newer physics-assisted 39-checkpoint ensemble from `codex/gnn-standardized-cpu`.

| Circuit | GNN accuracy (%) | XGBoost accuracy (%) |
|---|---:|---:|
| Divider | 100.00 | 100.00 |
| CORDIC | 100.00 | 100.00 |
| FMA32 | 79.77 | 100.00 |
| RV32IM | 96.21 | 99.72 |
| Router | 38.94 | 20.98 |
| FFT64 | 95.62 | 64.10 |
| **Overall** | **84.68** | **65.28** |

Accuracy means absolute slack error ≤0.1 ns. Overall accuracy pools all 12,052 eligible predictions. At ±0.2 ns, GNN achieves 99.33% and XGBoost 88.70%. GNN misses 11 of 5,527 timing violations; XGBoost misses 59. Both produce zero false alarms.

- [Full current results and provenance](results/physics_gnn_external_v2/README.md)
- [Paper-ready accuracy table](results/physics_gnn_external_v2/ieee_accuracy_table.png)
- [R² and median absolute error](results/physics_gnn_external_v2/r2_median_comparison.png)
- [GNN confusion matrices](results/physics_gnn_external_v2/physics_gnn_ensemble_confusion_matrices.png)
- [XGBoost confusion matrices](results/physics_gnn_external_v2/xgboost_confusion_matrices.png)
- [Current training metrics](results/training_metrics_physics_v2/README.md)

All 39 GNN checkpoints reproduced their published predictions before external inference. Models were frozen: no retraining or tuning. This is supplementary retrospective evaluation because circuit outcomes had previously been inspected. The Nangate45 preparation and timing references are reused. The separate 95.51% GNN development holdout benchmark is not the six-circuit result.

## Previous XGBoost development benchmark


The saved **v8 physics-assisted XGBoost configuration** predicts **18,469 of 19,686 endpoints** within +/-0.1 ns across 13 accepted repaired circuits. The same fixed physics-assisted recipe evaluated across all 13 whole-design holdouts also achieves **93.817942%**. JPEG is 75.33%; a 100% entry means every endpoint is within the tolerance, not zero error.

| Design | Correct / total | Within +/-0.1 ns |
|---|---:|---:|
| aes | 690/691 | 99.86% |
| dynamic_node | 2588/2588 | 100.00% |
| ethmac | 10499/10629 | 98.78% |
| fifo | 1094/1094 | 100.00% |
| gcd | 53/53 | 100.00% |
| jpeg | 3317/4403 | 75.33% |
| s298 | 20/20 | 100.00% |
| s344 | 26/26 | 100.00% |
| s386 | 13/13 | 100.00% |
| s400 | 27/27 | 100.00% |
| s510 | 13/13 | 100.00% |
| spi | 35/35 | 100.00% |
| uart | 94/94 | 100.00% |

Each evaluated circuit is excluded from fitting its model and preprocessing. Development repeatedly inspected these circuits, and the retained configuration makes per-design choices; these are **measured exploratory benchmark results, not an independent accuracy guarantee for new circuits**. The original netlist-only control and all protected configurations remain available. The new method additionally requires repaired physical parasitics (SPEF), Liberty timing tables and constraints; it is not a like-for-like netlist-only input comparison. No end-to-end STA speedup is claimed.

## First locked new-circuit evaluation

One fixed deployment model trained on the 13 development designs scored **610/610
endpoints within +/-0.1 ns** on two newly authored circuits: a 16-bit iterative
divider (121 endpoints) and an eight-stage CORDIC (489 endpoints). Predictions
were saved, hashed and pushed before OpenSTA reference scoring. Pooled MAE is
0.022624 ns, RMSE 0.031493 ns, and worst absolute error 0.088473 ns.

This is a limited two-circuit, same-library evaluation, not a representative
external benchmark or arbitrary-circuit accuracy guarantee. Both circuits have
only positive slack, so violation detection remains unevaluated. The 93.82%
development benchmark above is preserved separately. See the
[protocol, limitations and verification](docs/INDEPENDENT_VALIDATION_V1.md) and
[measured result bundle](results/independent_validation_v1/summary.json).

## Open the results and implementation

- [Final per-design metrics](results/xgboost_protected_designs_v8/fold_metrics.csv)
- [Final summary](results/xgboost_protected_designs_v8/summary.json), [every endpoint prediction](results/xgboost_protected_designs_v8/predictions.csv), [verification](results/xgboost_protected_designs_v8/audit.json)
- [Model selection manifest](results/xgboost_protected_designs_v8/model_manifest.json) and [portable replay bundle](results/xgboost_protected_designs_v8/replay_bundle.json)
- [Results explanation](docs/PIN_TIMING_V8_RESULTS.md)
- [Pin-specific physical timing implementation](scripts/pin_timing/pin_timing_features.py)
- [Fixed training command](scripts/pin_timing/train.py), [checkpoint replay](scripts/pin_timing/replay.py), [hand-computed tests](scripts/pin_timing/test_pin_timing_features.py)
- [Historical workbench source](archive/xgboost_workbench/README.md), [artifact index](docs/XGBOOST_ARTIFACT_INDEX.md)
- [Progress](docs/PROGRESS.md) and [daily log](docs/DAILY_LOG.md)

## Verify without retraining

From the repository root, using the existing WSL virtual environment:

```bash
venv/bin/python scripts/pin_timing/replay.py --device cuda:0
venv/bin/python scripts/pin_timing/test_pin_timing_features.py
```

CPU replay is available with `--device cpu`. The replay command checks model/input hashes, preprocessing train-design exclusions, dataset keys/labels, all 13 saved model predictions, retained fallback predictions and the 18,469 correct count. It does not retrain or overwrite outputs. Cached label-free features make this check independent of the original machine's Liberty/SPEF paths. [requirements-pin-timing-lock.txt](requirements-pin-timing-lock.txt) records the working Python environment; it is an environment snapshot, not a cross-platform installation guarantee.

To reproduce a single fixed GPU holdout in a new output folder:

```bash
venv/bin/python scripts/pin_timing/train.py --test-design jpeg --output results/pin_timing_reproduction/jpeg
```

Existing output directories are rejected. Training uses the cached physical features and excludes the selected design. GPU/software changes may introduce small numerical differences.

The physical extractor uses pin-specific Liberty rise/fall arcs, propagated slew, input driving-cell loading, setup constraints/uncertainty and sink-specific wire delays. XGBoost predicts the remaining correction:

```text
predicted_slack = clock_period - physical_residual - predicted_correction
```

Raw extraction requires the original accepted netlists/SPEF and the Nangate45 library. Set `FYP_LIBERTY` if the library is not at `~/OpenSTA/test/nangate45/Nangate45_typ.lib`. Large pre-existing physical proof artifacts are restored using [scripts/restore_repair_artifacts.py](scripts/restore_repair_artifacts.py) and the existing repair archive manifest. Historical run protocols intentionally preserve their original absolute paths and hashes; portable replay resolves the newly packaged relative paths instead.

## Baselines and collaboration

- Original uniform load-path XGBoost control: **64.685563%**, preserved in `results/xgboost_pinload_v1/`.
- Previous fallback v7: **81.037285%**, preserved in `results/xgboost_protected_designs_v7/`.
- Final retained v8: **93.817942%**; no retained design regressed from v7.
- Explicit all-design training-set scores live separately in `results/xgboost_all_design_training_v1/`; they are **not** the reported holdout benchmark.
- Original 13-design x 3-seed GNN comparison remains in `results/gnn_repaired_v1/`. Current collaborator GNN work is tracked separately in PR #1.

Before starting work, check [open issues](https://github.com/rahulprasathg/sta-prediction-using-gnn/issues) and [pull requests](https://github.com/rahulprasathg/sta-prediction-using-gnn/pulls) to avoid overlap. XGBoost history and milestones are tracked in [Issue #2](https://github.com/rahulprasathg/sta-prediction-using-gnn/issues/2). Preserve accepted artifacts; write new attempts into separate directories and record measured outcomes.
