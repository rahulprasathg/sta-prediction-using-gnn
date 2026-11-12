# Physics-assisted GNN results

All 39 runs completed and independently verified: 13 whole-design holdouts, seeds 42/43/44, 200 epochs, fixed ±100 ps tolerance. Source 6d929a2751ac8b446cadef6d7ffd05e51196cdec.

Physical inputs differ from structural controls. Neural contribution must be measured against physics alone. Published XGBoost v8 is contextual, not independently replayed here. Repeated circuits are exploratory; unseen confirmation is required.

## Every circuit

Accuracy is the equal-seed mean; SD is sample SD in percentage points. Physics alone is deterministic. Structural comparator is the previous head-dropout GNN.

| Circuit | Endpoints | Structural GNN % | Physics alone % | Physics GNN mean ± SD % | Change vs physics (pp) |
|---|---:|---:|---:|---:|---:|
| aes | 691 | 62.0357 | 100.0000 | 98.8905 ± 0.8480 | -1.1095 |
| dynamic_node | 2588 | 5.5770 | 70.1700 | 99.9356 ± 0.0590 | +29.7656 |
| ethmac | 10629 | 78.7311 | 76.1784 | 99.6770 ± 0.2336 | +23.4986 |
| fifo | 1094 | 66.1182 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| gcd | 53 | 32.7044 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| jpeg | 4403 | 42.2969 | 20.7359 | 80.9221 ± 4.5424 | +60.1862 |
| s298 | 20 | 68.3333 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| s344 | 26 | 70.5128 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| s386 | 13 | 41.0256 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| s400 | 27 | 49.3827 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| s510 | 13 | 46.1538 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| spi | 35 | 71.4286 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |
| uart | 94 | 46.8085 | 100.0000 | 100.0000 ± 0.0000 | +0.0000 |

## Overall metrics

| Weighting | Metric | GNN mean | Sample SD | Physics alone |
|---|---|---:|---:|---:|
| pooled | mae_ns | 0.032755015 | 0.001876385 | 0.090676901 |
| pooled | rmse_ns | 0.044482387 | 0.000534688 | 0.110246096 |
| pooled | within_100ps_percent | 95.511192387 | 1.126770242 | 65.488164178 |
| macro | mae_ns | 0.016377592 | 0.000899286 | 0.032568102 |
| macro | rmse_ns | 0.020643642 | 0.001030828 | 0.036122654 |
| macro | within_100ps_percent | 98.417321538 | 0.357715122 | 89.775712098 |

Pooled change versus structural GNN: +36.230485 percentage points (+61.116824% relative). Versus physics alone: +30.023028 points (+45.844968% relative).

Pooled weights all 19686 endpoints equally within a seed. Macro averages 13 design metrics, including design RMSE; seeds have equal weight. Three seeds do not establish statistical significance.

Regressions versus physics alone: aes. Regressions versus structural GNN: none. No per-design routing is used.

## Validation and reproducibility

All saved models replay on CPU, all 156 model/preprocessing/prediction/history artifact hashes match, source hashes match, training-only preprocessing and target scaling are refit, every endpoint label/key and all 200 learning rates are checked. Perturbing held-out labels cannot alter model inputs; perturbing held-out features/labels cannot alter training scalers or targets. No held-out calibration, checkpoint selection, early stopping, tree prediction or tolerance widening.

Training time summed across 39 runs: 723.6219590000001 seconds. Peak CUDA allocation: 295044608 bytes; reserved 413138944. Maximum saved-model CPU replay difference: 2.9802322387695312e-08 ns. Fit time excludes preprocessing/final inference/verification. Matched smoke CPU/GPU speedup: 5.6425x; see outputs/physics_smoke/validation.json. CUDA scatter reductions may be nondeterministic.

Run scripts/verify_physics.py with --results results/gnn_physics_gpu_v1 --report results/gnn_physics_gpu_comparison.json, then scripts/summarize_physics.py. Inference: scripts/infer_physics.py --model-dir results/gnn_physics_gpu_v1/seed_42/dynamic_node --design dynamic_node --device cpu. Expected output is outputs/physics_inference_example.json. See configs/gnn_physics_gpu_v1.json, docs/GNN_PHYSICS_EXPERIMENT.md and outputs/gnn_physics_manifest.json. Full per-seed metrics, paired changes and largest errors are in results/gnn_physics_gpu_comparison.json. Previous models and failed experiments are preserved.
