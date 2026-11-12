# Timing slack prediction for VLSI circuits

## Published model results

Accuracy is the percentage of endpoint slack predictions within +/-0.1 ns of OpenSTA.

| Evaluation | Model | Pooled accuracy |
|---|---|---:|
| 13-design development holdouts, mean of seeds 42/43/44 | Structural head-dropout GNN | 59.28% +/- 2.41 percentage points |
| 13-design development holdouts, mean of seeds 42/43/44 | Physics-assisted GNN | **95.51% +/- 1.13 percentage points** |
| 13-design development holdouts | Physics-assisted XGBoost v8 | 93.82% |
| Six-circuit external/deployment collection, 12,052 endpoints | Frozen XGBoost deployment model | 65.28% |
| Same six-circuit collection | Separate 39-checkpoint GraphSAGE ensemble | 31.87% |

Development GNN values are the mean and sample standard deviation across three seeds. The physics-assisted GNN scores **99.94% +/- 0.06 percentage points on dynamic_node**. Each development run excludes the evaluated design from training and preprocessing. Development circuits were repeatedly inspected, and the physical models use richer electrical inputs than the structural GNN.

The six-circuit collection evaluates a separate GraphSAGE ensemble. Its 31.87% score must be attributed to that ensemble. The 95.51% physics-assisted GNN has completed saved-model validation on the development holdouts, and its fresh-circuit evaluation remains pending. The external comparison includes four circuits predicted before reference extraction and two earlier authored circuits with a retrospective GNN comparison.

- [Physics-assisted GNN results, every circuit and reproduction commands](docs/GNN_PHYSICS_RESULTS.md)
- [Structural GNN results](docs/GNN_HEAD_DROPOUT_RESULTS.md)
- [GNN saved-model audit and Linux validation setup](validation/linux/README.md)
- [Six-circuit external evaluation, metrics and limitations](results/external_validation_v1/VALIDATION_RESULTS.md)
- [First two-circuit deployment evaluation](docs/INDEPENDENT_VALIDATION_V1.md)

PRs #1, #3 and #4 are merged into main. These reports, model artifacts, validation/deployment code and historical XGBoost audit are available together.

## XGBoost v8 development benchmark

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
- Original 13-design x 3-seed GNN comparison remains in `results/gnn_repaired_v1/`. The structural and physics-assisted GNN work from PR #1 is merged into main; reports are linked above.

Before starting work, check [open issues](https://github.com/rahulprasathg/sta-prediction-using-gnn/issues) and [pull requests](https://github.com/rahulprasathg/sta-prediction-using-gnn/pulls) to avoid overlap. XGBoost history and milestones are tracked in [Issue #2](https://github.com/rahulprasathg/sta-prediction-using-gnn/issues/2). Preserve accepted artifacts; write new attempts into separate directories and record measured outcomes.
