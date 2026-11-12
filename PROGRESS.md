# Current project progress

## 2026-11-13: corrected GNN evaluation published

The current evaluation uses the newer physics-assisted GNN with 39 frozen checkpoints from branch codex/gnn-standardized-cpu. All checkpoints independently replayed within 3e-8 ns. Six-circuit accuracy within ±0.1 ns: GNN 84.6830%, XGBoost 65.2838%. Within ±0.2 ns: GNN 99.3279%, XGBoost 88.6990%. No retraining or new STA run.

Training accuracy within ±0.1 ns: GNN checkpoint predictions 99.8936%, XGBoost 99.9898%. GNN training counts repeat each endpoint across the 36 checkpoints trained on its design. Training labels have no timing violations.

- [Current external results](results/physics_gnn_external_v2/README.md)
- [Current training results](results/training_metrics_physics_v2/README.md)

Superseded structural-GNN external reports and images are removed from the branch's current files. Shared preparation/reference evidence and historical development experiments remain available. This is a retrospective supplementary evaluation; no independent new-test claim.
