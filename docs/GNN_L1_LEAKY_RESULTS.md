# LeakyReLU L1 evaluation

All 39 runs completed: 13 whole-design holdouts, seeds 42/43/44, 200 epochs, four CPU threads. Tolerance remains ±0.1 ns versus OpenSTA. Independently replayed all 39 saved models; verified 156 artifact hashes, training source hashes, training splits, endpoint identities and labels.

| Metric | Mean | Sample SD |
|---|---:|---:|
| Pooled within100ps (%) | 58.576315 | 1.797833 |
| Macro within100ps (%) | 51.330392 | 4.445396 |
| Pooled MAE (ns) | 0.177463501 | 0.004106966 |
| Pooled RMSE (ns) | 0.295041008 | 0.020953508 |
| Macro MAE (ns) | 0.151249817 | 0.005106438 |
| Macro RMSE (ns) | 0.196824345 | 0.002570573 |

Pooled within100ps by seed: 42 = 58.884486%, 43 = 60.200142%, 44 = 56.644316%. All seeds contribute equally to the reported mean; no best-seed selection.

Compared with L1 at 58.1038978631%, the gain is 0.4724169461 percentage points / 0.8130555151% relative. Macro accuracy rises from 50.060413% to 51.330392%. Both pooled MAE and RMSE improve. This is the strongest completed pooled result, but the small mean gain is not evidence of statistical significance or guaranteed improvement on unseen designs. Preserve the L1 baseline.

Three designs regress in mean within100ps versus L1: gcd -3.144654 points, jpeg -1.203725 points, spi -6.666667 points. Eight improve and two are effectively unchanged. Full per-seed macro/pooled metrics and per-design changes are in results/gnn_l1_leaky_comparison.json. Reproduce with scripts/analyze_gnn_l1_leaky.py.

Repeated exploratory use of these holdouts requires fresh-design confirmation. No tree blending, label leakage, tolerance change or partial-run promotion. No next candidate has been prepared or launched.
