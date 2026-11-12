# Controlled CUDA LeakyReLU L1 baseline

All 39 runs completed and independently verified: 13 whole-design holdouts × seeds 42/43/44 × 200 epochs. Source commit d0b7cf33a0c7f8802c4fbe9c2da9376066e08803. Architecture, training-only preprocessing, seeds, loss, Adam optimizer and absolute-epoch learning-rate schedule are unchanged. Precision is float32; AMP and TF32 are disabled. Tolerance remains absolute error ≤0.1 ns versus OpenSTA.

| Metric | GPU mean | GPU sample SD | CPU best mean |
|---|---:|---:|---:|
| pooled within_100ps_percent | 57.753394968 | 2.608641069 | 58.576314809 |
| pooled mae_ns | 0.179856504 | 0.004462197 | 0.177463501 |
| pooled rmse_ns | 0.297417820 | 0.022364527 | 0.295041008 |
| macro within_100ps_percent | 51.071354117 | 4.270861040 | 51.330392355 |
| macro mae_ns | 0.152124970 | 0.005046042 | 0.151249817 |
| macro rmse_ns | 0.197280114 | 0.003372508 | 0.196824345 |

Mean pooled accuracy change: −0.822919842 percentage points / −1.404867896% relative versus the best CPU LeakyReLU result. GPU seed accuracies: 42 = 57.944732297%, 43 = 60.261099258%, 44 = 55.054353348%. Paired GPU−CPU changes: −0.939754140, +0.060957025, −1.589962410 points. The small three-seed comparison does not establish a statistically reliable backend effect. CPU LeakyReLU remains the strongest completed standalone model; preserve it and the preceding L1 model.

## Per-design comparison

| Design | GPU mean within100ps (%) | GPU−CPU points |
|---|---:|---:|
| aes | 56.922335 | 0.771828 |
| dynamic_node | 5.551262 | -0.734158 |
| ethmac | 77.439082 | -1.310879 |
| fifo | 65.265082 | -0.975015 |
| gcd | 35.849057 | -0.000000 |
| jpeg | 39.533651 | -0.007571 |
| s298 | 70.000000 | -1.666667 |
| s344 | 78.205128 | 0.000000 |
| s386 | 35.897436 | 0.000000 |
| s400 | 39.506173 | 1.234568 |
| s510 | 38.461538 | -2.564103 |
| spi | 69.523810 | -0.952381 |
| uart | 51.773050 | 2.836879 |

Meaningful regressions (ignoring roundoff below 1e-9 point): dynamic_node, ethmac, fifo, jpeg, s298, s510 and spi. Three improve and three are unchanged. Worst mean accuracy designs: dynamic_node 5.551262%, gcd 35.849057%, s386 35.897436%, s510 38.461538%. Large-error examples are in the comparison JSON; these are reporting results, not candidate-selection evidence.

Pooled metrics weight every endpoint equally within each seed (19,686 endpoints). Macro metrics average the 13 design metrics, including design RMSE. Across-seed means give the three seeds equal weight; sample SD uses ddof=1. Relative change is not the new accuracy.

## Runtime and replay

Measured matched-workload speedup is 5.752×: CPU 0.60747706 versus CUDA 0.10561068 seconds/epoch, 3 warm-up + 5 measured epochs. Actual sum of 39 fold training times, including checkpoints, was 680.5514343 seconds (11.34 minutes), excluding preprocessing, final inference/verification and the interruption. Peak allocated CUDA memory 296,110,592 bytes; peak reserved 427,819,008 bytes. Runtime improvement is separate from accuracy.

One chat interruption stopped training after 32 complete folds and epoch 100 of seed44/s298. Process inspection found no active job before resuming the identical command. The runner verified/skipped the 32 complete folds, restored epoch/optimizer/history and Python/NumPy/CPU/CUDA RNG states, and continued the fixed schedule. All final histories contain epochs 1–200. CUDA scatter reductions may be nondeterministic, and CPU/GPU Adam dispatch differs; no bitwise CPU/GPU or resume equivalence is claimed.

Independent verification replayed all 39 saved models on CPU, verified all 156 model/preprocessing/prediction/history hashes plus source hashes, refit training-only preprocessing and target standardization, checked holdout exclusion, aligned endpoints/labels, checked every learning rate and finite values, and regenerated all metrics from predictions. Maximum CPU replay difference was 9.5367431640625e-7 ns; the frozen replay tolerance was rtol=1e-5, atol=1e-5 ns. This does not change scoring tolerance.

These are repeatedly inspected exploratory holdouts. Genuinely unseen-design confirmation remains required. No new neural candidate has been prepared or launched.
