# Training-only target standardization: CPU experiment

Status: all 39 runs completed. See GNN_CPU_PROGRESS.md for final results.
No candidate replaces the original baseline until all folds are reviewed.

The fixed change is to standardize `clock_period_ns - slack_ns` using the
mean and population standard deviation of training endpoints only. The
model output is transformed back before slack reconstruction. Keep the
original 3-layer, width-64 GraphSAGE, Adam 0.001, 200 epochs, and equal
endpoint weighting. Fit all feature preprocessing on the 12 training
designs. Do not use held-out labels for early stopping or tuning.

This is exploratory: ETHMAC was selected after inspecting existing errors,
and target standardization was chosen after a single-fold pilot. Prior
holdout inspection also informed the original experiment. New untouched
designs are needed for stronger generalization claims.

## Pilot evidence (ETHMAC, seed 42, CPU)

| Objective | MAE ns | RMSE ns | Within +/-0.1 ns |
|---|---:|---:|---:|
| Original squared error | 0.746978 | 0.784975 | 5.43% |
| Absolute error | 0.841052 | 0.886108 | 7.67% |
| Standardized target, squared error | 0.261901 | 0.289343 | 3.11% |

The candidate reduced error magnitude but worsened the strict tolerance
rate in this pilot. Absolute-error loss was rejected on MAE grounds.
Neither pilot establishes all-design improvement. XGBoost's ETHMAC MAE
is 0.131290 ns. Checkpoints reproduced their saved predictions locally.

## Run and resume

```sh
python scripts/train_gnn_standardized.py
```

The CPU environment used Python 3.12.13 and PyTorch 2.9.1+cpu. The Windows
package snapshot is `requirements-cpu-windows-lock.txt`.

Run the same command to resume. Recovery checkpoints are saved every 20
epochs. A completed fold is skipped only after configuration and artifact
hash verification. Changing the source/configuration requires a new output
directory. Keep code unchanged while a sweep is running.

Outputs: `results/gnn_standardized_v1/`. Each fold saves model weights,
preprocessing, prediction rows, history, metrics and hashes. Target mean
and scale are saved in the checkpoint. `status.json` records completed
versus planned runs; partial comparison tables cover completed folds only.

Compare macro MAE, pooled MAE/RMSE and within-100ps percentage across all
13 designs for every seed, plus variability across seeds. The reference
GNN was trained on GPU; the candidate runs on CPU, so the comparison is
not a perfectly paired hardware experiment. The seed-42 ETHMAC CPU
baseline closely reproduced the original GPU result. XGBoost rows are
reused across seeds, not independent baseline runs. These timing labels
contain no violations, so violation detection remains unassessed.

Validation completed before launch: two-epoch smoke run, checkpoint reload,
verified-completion resume, and seven existing parser tests.

