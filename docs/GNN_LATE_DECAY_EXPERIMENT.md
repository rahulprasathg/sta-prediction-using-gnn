> Completed39runs; independently verified39model replays and156artifact hashes. Pooled accuracy53.1952%, a0.3861percentage-point regression versus original decay. Not promoted. See results/gnn_late_decay_comparison.json. Launch notes below are historical.

# Delayed decay: fixed 39-run protocol

Single change from verified decay GNN: Adam learning rate remains0.001 for epochs1–150, then cosine-decays to0.0001 at epoch200 (previously decay began after100). The epoch directly determines learning rate, including after recovery. Same standalone output-offset path GraphSAGE, endpoint-weighted standardized MSE, initialization, train-only preprocessing, seeds42/43/44,13whole-design holdouts,200epochs,4CPUthreads. Output results/gnn_late_decay_v1. No training budget increase or held-out checkpoint selection.

Motivation: all39 predecessor training histories continued decreasing between epochs180 and200. This motivates testing whether the previous decay reduced optimization progress too early; it does not establish improved generalization. The150epoch boundary is fixed before this sweep and is not fitted to held-out labels.

Primary comparator: decay53.5812252362%mean pooled within100ps (sampleSD1.27139). Also report offset,balanced,path and earlier baselines. After all39 complete, align endpoints/labels, verify hashes/train splits and replay models. Report perseed macro/pooled MAE,RMSE,within100ps; means/sampleSD; perdesign regressions and percentagepoint/relative changes. Preserve the best completed model if this candidate regresses. Reused exploratory holdouts require fresh-design confirmation.

Full evaluation has not started. Run .venv/Scripts/python.exe scripts/train_gnn_late_decay.py from the project directory. Never duplicate an existing process; wrapper/runtime are one job. Training sources remain frozen after launch.

