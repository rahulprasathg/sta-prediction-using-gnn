# Fixed pin-load XGBoost ablation — 31 October 2026

Issue #2, milestone 2. The original baseline remains selected. This ablation did not improve accuracy.

| Model | Within ±0.1 ns | Pooled MAE ns | Pooled RMSE ns |
|---|---:|---:|---:|
| Fresh GPU load-path baseline | 64.685563% | 0.122459126 | 0.228368012 |
| Same model plus eight pin-load features | 59.209591% | 0.146754478 | 0.245022691 |

Change: -5.475973 percentage points. The candidate gained 1,126 endpoint hits but lost 2,204 (net -1,078). AES improved from 35.89% to 62.37%, but JPEG fell 42.99% to 28.09%, FIFO 49.91% to 28.61%, and ETHMAC 81.74% to 78.66%. No per-design winner selection is allowed.

## Method and verification
One fixed paired experiment, all 13 leave-one-design-out folds, equal endpoint weights, seed 42, 300 depth-four trees, learning rate 0.05, squared-error residual target and RTX 4050 CUDA training. Parameters and eight added feature names were recorded before fitting. Encoders/scalers use training designs only. The core loader in this local run has an optional training-design-count parameter added for an earlier experiment, but this run uses its default 12-design behavior; the recorded local source hash therefore differs from main. No rejected GNN v2 code or outputs are included in this PR.

Features use scalar Liberty input capacitances and drive strengths, connected input-pin loads, the configured 3.898636 fF output load, and register-bounded sum/max path summaries. Pin capacitance counts each connected pin, including multiple pins on the same sink. Physical clock/control loads contribute to electrical loading but their edges do not propagate as data paths. No STA arrival/required/slack values enter new feature extraction. No wire capacitance or actual slew is modeled. Multiple output-pin loads are reduced to a cell-level maximum; this is a proxy, not timing analysis.

Checks passed for a known Liberty capacitance, alias and multiple-pin loading, output load, register launch/capture boundaries, and independence from poisoned labels. Accepted netlist hashes and prepared graph hashes were checked. All 26 saved tree checkpoints reproduced predictions, CUDA was verified, and all 19,686 endpoint labels aligned. The freshly trained baseline reproduces the published 64.685563% tolerance rate. MAE differs only at about 1.4e-8 ns from the earlier CPU baseline; bitwise CPU/GPU equivalence is not claimed.

No hyperparameter selection or early stopping was performed. This single exploratory ablation does not establish that all electrical features are unhelpful. It rejects this specific feature bundle with the fixed recipe. Existing inspected holdouts are not an untouched final test.

## Artifacts and reproduction
Committed: source, protocol, fold metrics, summary. Local-only artifacts in /home/rahul/fyp/results/xgboost_pinload_v1 include 26 weights, 13 preprocessors, per-design predictions and extracted features. Original datasets and models are unchanged.

Run with the project virtualenv:

```sh
venv/bin/python scripts/xgboost_pinload_experiment.py --output results/xgboost_pinload_reproduction --check-only
venv/bin/python scripts/xgboost_pinload_experiment.py --output results/xgboost_pinload_reproduction
```

The script expects the existing /home/rahul/fyp environment and Nangate45 library. Output must be a new directory. To reproduce the script hash exactly, use the recorded local source snapshot; moving the script into the repository does not affect the data or algorithm.

## Next bounded step
Retain the load-path baseline. Before another full outer-fold experiment, establish inner whole-design validation and investigate whether the representation collapses timing-distinct paths (pin identity, transition direction, or reconvergent paths) or lacks representative training circuits. Do not fit held-out per-design offsets, repeat the collaborator's completed sweeps, or launch a blind parameter search. Collaborator commit 4a7d019 separately owns the running standalone path-GNN experiment.
