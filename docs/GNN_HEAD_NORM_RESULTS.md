# Head-normalized dropout GPU evaluation

All 39 runs completed and independently verified: 13 whole-design holdouts × seeds 42/43/44 × 200 epochs, fixed ±0.1 ns versus OpenSTA. Only additional neural change relative to head dropout: per-endpoint head LayerNorm(eps=1e-5), retaining dropout0.10. Training source commit 4000f9b79dcfe511813350f0266df340647f7544.

## dynamic_node focus

| Model | Mean within100ps (%) | Sample SD (points) |
|---|---:|---:|
| best_cpu | 6.285419887 | 2.655021606 |
| controlled_gpu | 5.577022154 | 1.066861844 |
| candidate | 3.348789284 | 0.135698786 |
Candidate versus best_cpu: -2.936630603 percentage points / -46.721311475% relative. This is a change, not the new accuracy.
Candidate versus controlled_gpu: -2.228232870 percentage points / -39.953810624% relative. This is a change, not the new accuracy.

| Seed | CPU (%) | GPU control (%) | Candidate (%) |
|---|---:|---:|---:|
| 42 | 4.714065 | 5.834621 | 3.361669 |
| 43 | 4.791345 | 4.404946 | 3.477589 |
| 44 | 9.350850 | 6.491499 | 3.207110 |

Three reused-design seeds do not establish statistical significance or fresh-design generalization. No seeds/designs excluded; no calibration or tolerance change.

## Overall metrics

| Metric | Candidate mean | Sample SD |
|---|---:|---:|
| pooled mae_ns | 0.202220436 | 0.021613389 |
| pooled rmse_ns | 0.264491220 | 0.002520875 |
| pooled within_100ps_percent | 28.599004369 | 17.394020679 |
| macro mae_ns | 0.140236605 | 0.005084500 |
| macro rmse_ns | 0.171828152 | 0.004032769 |
| macro within_100ps_percent | 44.744160122 | 2.404197394 |

Overall pooled accuracy change versus controlled GPU: -30.681702733 points; versus best CPU: -29.977310441 points. Pooled weights every endpoint equally within a seed (19,686 endpoints); macro averages the 13 design metrics, including RMSE. Seeds are equally weighted; sample SD uses ddof=1.

## Every circuit

| Circuit | CPU (%) | GPU control (%) | Candidate (%) | Candidate−CPU points |
|---|---:|---:|---:|---:|
| aes | 56.150507 | 62.035697 | 66.328992 | +10.178485 |
| dynamic_node | 6.285420 | 5.577022 | 3.348789 | -2.936631 |
| ethmac | 78.749961 | 78.731144 | 27.352840 | -51.397121 |
| fifo | 66.240098 | 66.118221 | 13.680683 | -52.559415 |
| gcd | 35.849057 | 32.704403 | 45.911950 | +10.062893 |
| jpeg | 39.541222 | 42.296919 | 42.660307 | +3.119085 |
| s298 | 71.666667 | 68.333333 | 58.333333 | -13.333333 |
| s344 | 78.205128 | 70.512821 | 53.846154 | -24.358974 |
| s386 | 35.897436 | 41.025641 | 30.769231 | -5.128205 |
| s400 | 38.271605 | 49.382716 | 62.962963 | +24.691358 |
| s510 | 41.025641 | 46.153846 | 48.717949 | +7.692308 |
| spi | 70.476190 | 71.428571 | 80.952381 | +10.476190 |
| uart | 48.936170 | 46.808511 | 46.808511 | -2.127660 |

Regressions versus best CPU: dynamic_node, ethmac, fifo, s298, s344, s386, uart. Preserve all completed baselines and report the full tradeoff; no per-circuit model routing or tree hybrid is introduced.

## Verification and runtime

All 39 saved models replay on CPU; all 156 artifact hashes and training-source hashes match. Preprocessing and target normalization are independently refit from the training designs for each fold; splits exclude the held-out circuit; endpoint identities and labels align with both reference methods. All 200 epochs, exact absolute-epoch learning rates, finite predictions and reconstructed metrics pass. Held-out labels are used only for final evaluation; no held-out checkpoint selection or early stopping.

Sum of fit times: 727.851101 seconds, excluding preprocessing, final inference and verification. Peak allocated CUDA bytes 294411264; peak reserved 411041792. Maximum CPU replay error 3.5762786865234375e-07 ns (frozen rtol=1e-5, atol=1e-5 ns). Numerical replay tolerance does not change the ±0.1 ns scoring threshold. CUDA scatter reductions may be nondeterministic.

Full per-seed pooled/macro MAE/RMSE/within100ps, paired changes, per-design results, largest errors and artifact hashes: results/gnn_head_norm_gpu_comparison.json. Target details: results/gnn_head_norm_dynamic_node.json. Circuit table: results/gnn_head_norm_circuit_accuracy.csv. Reproduce with scripts/verify_head_norm.py then scripts/summarize_head_norm_focus.py. No fresh-design generalization claim; unseen confirmation remains required.


Decision: reject LayerNorm for within100ps accuracy. dynamic_node3.3487892839% (SD0.1356987861), −2.9366306028 points versus CPU6.2854198867%; overall28.5990043686% (SD17.3940206786), −30.6817027329 points versus strongest completed dropout59.2807071015%. MAE/RMSE do not substitute for the accuracy objective. Preserve dropout and CPU reference. No next candidate is prepared until this failure is published.
