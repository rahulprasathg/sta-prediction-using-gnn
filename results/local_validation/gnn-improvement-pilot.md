# First CPU improvement experiments

ETHMAC whole-design holdout, seed 42, 200 epochs; 12 training designs, 9,057 training endpoints, 10,629 held-out endpoints. Architecture, optimizer, learning rate and endpoint weighting were fixed. Preprocessing and target mean/standard deviation used only training designs. No held-out early stopping was used. Earlier holdout inspection and the choice of ETHMAC make these exploratory pilots.

| Experiment | Mean absolute error (ns) | RMSE (ns) | Within ±0.1 ns |
|---|---:|---:|---:|
| Original objective, rerun on CPU | 0.746978 | 0.784975 | 5.43% |
| Absolute-error objective | 0.841052 | 0.886108 | 7.67% |
| Training-only target standardization, squared-error objective | 0.261901 | 0.289343 | 3.11% |

Target standardization reduced average error by about 65% and RMSE by about 63% relative to the paired CPU baseline. However, fewer predictions met the strict 100 ps tolerance. This is an improvement in error magnitude on one fold and seed, not a demonstrated improvement in overall accuracy. XGBoost remains better on this fold (MAE 0.131290 ns).

Absolute-error loss was rejected on average-error grounds. The standardized-target variant is a candidate for further validation; it has not replaced the original model. Both pilots saved checkpoints, predictions, training histories and protocol files in the complete project's `results/gnn_cpu_pilot` directory. Saved checkpoints reproduce their predictions after reloading. Each full training run took about 80 seconds on this machine.

Next: apply the fixed standardization recipe across all 13 held-out designs and three seeds, reporting both error magnitude and within-tolerance rates. Do not select seeds or configurations separately for each held-out design. Reassess aggregate performance before promoting the candidate. New untouched designs will be needed for a stronger generalization claim.

The runnable experiment driver is `work/gnn_cpu_experiment.py`, with `--objectives standardized_mse`, a new `--tag`, and `--design`. It currently fixes seed 42; add an explicit seed parameter for the multi-seed validation. Existing models and source files were not replaced.
