# Head-dropout GPU evaluation

All 39 runs completed and independently verified: 13 whole-design holdouts × seeds 42/43/44 × 200 epochs, fixed ±0.1 ns versus OpenSTA. Only neural change: 10% prediction-head dropout. Training source commit 486c547ca650356869fb120505e7626188374d35.

## dynamic_node focus

| Model | Mean within100ps (%) | Sample SD (points) |
|---|---:|---:|
| best_cpu | 6.285419887 | 2.655021606 |
| controlled_gpu | 5.551262236 | 1.529247655 |
| candidate | 5.577022154 | 1.066861844 |
Candidate versus best_cpu: -0.708397733 percentage points / -11.270491803% relative. This is a change, not the new accuracy.
Candidate versus controlled_gpu: +0.025759918 percentage points / +0.464037123% relative. This is a change, not the new accuracy.

| Seed | CPU (%) | GPU control (%) | Candidate (%) |
|---|---:|---:|---:|
| 42 | 4.714065 | 4.482226 | 5.834621 |
| 43 | 4.791345 | 4.868624 | 4.404946 |
| 44 | 9.350850 | 7.302937 | 6.491499 |

Three reused-design seeds do not establish statistical significance or fresh-design generalization. No seeds/designs excluded; no calibration or tolerance change.

## Overall metrics

| Metric | Candidate mean | Sample SD |
|---|---:|---:|
| pooled mae_ns | 0.170058133 | 0.004114109 |
| pooled rmse_ns | 0.280623897 | 0.009476157 |
| pooled within_100ps_percent | 59.280707101 | 2.413026619 |
| macro mae_ns | 0.141166109 | 0.004702083 |
| macro rmse_ns | 0.179593256 | 0.005758276 |
| macro within_100ps_percent | 52.392988045 | 3.262301069 |

Overall pooled accuracy change versus controlled GPU: +1.527312134 points; versus best CPU: +0.704392292 points. Pooled weights every endpoint equally within a seed (19,686 endpoints); macro averages the 13 design metrics, including RMSE. Seeds are equally weighted; sample SD uses ddof=1.

## Every circuit

| Circuit | CPU (%) | GPU control (%) | Candidate (%) | Candidate−CPU points |
|---|---:|---:|---:|---:|
| aes | 56.150507 | 56.922335 | 62.035697 | +5.885191 |
| dynamic_node | 6.285420 | 5.551262 | 5.577022 | -0.708398 |
| ethmac | 78.749961 | 77.439082 | 78.731144 | -0.018816 |
| fifo | 66.240098 | 65.265082 | 66.118221 | -0.121877 |
| gcd | 35.849057 | 35.849057 | 32.704403 | -3.144654 |
| jpeg | 39.541222 | 39.533651 | 42.296919 | +2.755697 |
| s298 | 71.666667 | 70.000000 | 68.333333 | -3.333333 |
| s344 | 78.205128 | 78.205128 | 70.512821 | -7.692308 |
| s386 | 35.897436 | 35.897436 | 41.025641 | +5.128205 |
| s400 | 38.271605 | 39.506173 | 49.382716 | +11.111111 |
| s510 | 41.025641 | 38.461538 | 46.153846 | +5.128205 |
| spi | 70.476190 | 69.523810 | 71.428571 | +0.952381 |
| uart | 48.936170 | 51.773050 | 46.808511 | -2.127660 |

Regressions versus best CPU: dynamic_node, ethmac, fifo, gcd, s298, s344, uart. Preserve all completed baselines and report the full tradeoff; no per-circuit model routing or tree hybrid is introduced.

## Verification and runtime

All 39 saved models replay on CPU; all 156 artifact hashes and training-source hashes match. Preprocessing and target normalization are independently refit from the training designs for each fold; splits exclude the held-out circuit; endpoint identities and labels align with both reference methods. All 200 epochs, exact absolute-epoch learning rates, finite predictions and reconstructed metrics pass. Held-out labels are used only for final evaluation; no held-out checkpoint selection or early stopping.

Sum of fit times: 737.566338 seconds, excluding preprocessing, final inference and verification. Peak allocated CUDA bytes 294407168; peak reserved 411041792. Maximum CPU replay error 4.76837158203125e-07 ns (frozen rtol=1e-5, atol=1e-5 ns). Numerical replay tolerance does not change the ±0.1 ns scoring threshold. CUDA scatter reductions may be nondeterministic.

Full per-seed pooled/macro MAE/RMSE/within100ps, paired changes, per-design results, largest errors and artifact hashes: results/gnn_head_dropout_gpu_comparison.json. Target details: results/gnn_head_dropout_dynamic_node.json. Circuit table: results/gnn_head_dropout_circuit_accuracy.csv. Reproduce with scripts/verify_head_dropout.py then scripts/summarize_head_dropout_focus.py. No fresh-design generalization claim; unseen confirmation remains required.


Selection: head dropout is the strongest completed overall mean pooled result at 59.2807071015% (sample SD 2.4130266189 points), +0.7043922923 points / +1.2025206683% relative versus the previous CPU best. Preserve it. This small three-seed gain is exploratory, not statistically established. The dynamic_node goal was not met: 5.5770221535% versus CPU 6.2854198867%, −0.7083977331 points. The CPU model remains the target reference. No new candidate is prepared yet; publish this complete evaluation before another neural change.
