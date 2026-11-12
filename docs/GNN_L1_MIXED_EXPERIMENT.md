# Fixed mixed-loss GNN

Single change from best three-layer width64 L1: standardized endpoint loss is abs(error)+0.1*error^2. All other settings unchanged, including Adam withoutL2, cosine schedule, preprocessing, target, seeds42/43/44,13whole-designholdouts,200epochs,4CPUthreads. Output results/gnn_l1_mixed_v1. No tree blending or tolerance change.

Motivation: L1 improved within100ps but slightly worsened pooled RMSE; prior training-only seed42/AES diagnosis showed largest10%errors contributing76.15%of squared loss. A fixed small squared-error term tests a compromise between constant L1 gradients and tail correction. Coefficient0.1 in standardized units is fixed, not fitted to held-out data. This may regress; no improvement claim before all39 complete. Repeated exploratory holdouts require fresh-design confirmation.

Six-layer predecessor completed39runs:53.7743%(SD4.42564), a4.3296percentage-point regression versus L1. All39models replayed and156artifact/source hashes verified. Pooled RMSE0.283298ns improves, macro accuracy46.0367% declines. Retain L1 58.1039% as primary baseline. Full metrics:results/gnn_l1_deep_comparison.json.

Completed all 39 runs. Independent analysis replayed 39 models, verified 156 artifact hashes and source hashes, and aligned endpoints, labels and training splits. Mean pooled within100ps is 56.96603339% (sample SD 2.2905364), down 1.13786447 percentage points / 1.958327% relative versus L1. Macro accuracy is 49.66953357%; pooled MAE 0.183454227 ns and RMSE 0.305639475 ns. Candidate rejected; retain L1 at 58.10389786%. Full per-seed, macro, pooled and per-design evidence: results/gnn_l1_mixed_comparison.json; reproducible analyzer: scripts/analyze_gnn_l1_mixed.py.

