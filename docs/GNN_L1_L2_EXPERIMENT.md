> Completed and independently verified:57.6501% pooled accuracy, a0.4538percentage-point regression versus L1. Not promoted. See GNN_L1_L2_RESULTS.md; launch notes below are historical.

# L1 with fixed L2 regularization

Single change from the verified L1 runner: torch.optim.Adam weight_decay=1e-4 (coupled L2 penalty on all parameters). Keep absolute-error loss, target representation, train-only preprocessing, architecture, initialization, learning-rate schedule, seeds42/43/44, all13 whole-design holdouts, 200epochs and four CPU threads. No held-out tuning, early stopping or threshold change. Output: results/gnn_l1_l2_v1. Source frozen after launch.

Training-only diagnosis on saved L1 seed42/AES fold:18,995 training endpoints; MAE0.0280817ns;95.5515% within100ps; parameter L2 norm15.24798. The full previous held-out score is58.1039%. This gap motivates a regularization test but does not prove overfitting causes the gap; distribution shift and missing features may matter. The fixed1e-4 strength is an ablation choice, not selected from held-out performance.

Primary reference L1:58.1038978631% pooled within100ps, SD1.34965. Compare all39 aligned folds against L1,decay,offset,balanced,path, with per-seed macro/pooled MAE,RMSE,within100ps,means/sampleSD,per-design changes and percentagepoint/relative gains. Verify artifacts, source hashes, training splits and saved-model replay before promotion. Reused exploratory holdouts require fresh-design confirmation. Preserve best on regression.

Validation passed: actual runner coefficient checked, coupled-L2 shrinkage with zero data gradient, full training epoch with finite gradients, optimizer-state serialization preserving weight decay, and691endpoint model/preprocessing replay. Full training has NOT started. Run .venv/Scripts/python.exe scripts/train_gnn_l1_l2.py from project directory. No duplicate jobs; Python wrapper/runtime pairs count as one job.

