# Output-offset GNN completed evaluation

All 39 runs completed: 13 whole-design holdouts, seeds 42/43/44, 200 epochs, four CPU threads. Independent verification replayed 39 models and checked 156 artifact hashes, source hashes, training splits, endpoint identities and labels.

Pooled within 100 ps: 52.6753% (sample SD 1.6754), versus path 50.5706%. Gain: 2.1047 percentage points / 4.1619% relative. Pooled MAE 0.185951 ns; RMSE 0.300908 ns. Macro accuracy 39.8554%, versus path 42.9413%; seven designs regress. Preserve path alongside the new primary-metric leader. Full per-seed metrics, variability and per-design changes are in results/gnn_output_offset_comparison.json. Reused exploratory holdouts need fresh-design confirmation.

## Next fixed ablation: equal-design loss

scripts/train_gnn_balanced.py changes only the output-offset runner's loss aggregation: mean standardized squared error per training design, averaged over the 12 training designs. Architecture, target normalization, optimizer, learning rate, fixed 200 epochs, seeds and CPU threads remain unchanged. Training-only design weighting tests whether endpoint imbalance contributes to poor macro performance; improvement is not guaranteed. No test labels determine weights. Output directory: results/gnn_balanced_v1. Compare all 39 runs against output-offset and path, including pooled and macro MAE/RMSE/within100ps, sample SD and per-design regressions. Do not promote on partial results.

Balanced training completed all39 runs and independent replay/hash verification. Its pooled accuracy52.4569% did not beat output-offset52.6753%; see GNN_DECAY_EXPERIMENT.md for tradeoffs and the running next candidate. Complete path,Huber,max,output-offset and balanced evidence is published;995local artifact-file Git hashes match the remote tree at commit64897f55db6ce423fd8e337ff60f4f1c41c013e0. Source/protocol/analysis and PR description accompany the artifacts. No merge.

