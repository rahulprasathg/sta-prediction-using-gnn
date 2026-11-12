# Completed decay evaluation

All39 runs completed and independently verified:39saved-model replays,156artifact hashes, source hashes, train splits and endpoint/label alignment. Mean pooled within100ps53.5812%, sample SD1.2714, versus output-offset52.6753%: +0.9059percentage points/+1.7198%relative. Decay is the new best completed model on the primary metric.

Pooled MAE0.183539ns and RMSE0.300826ns; macro MAE0.174436ns, RMSE0.217846ns, within100ps41.1972%(SD2.2067). Balanced remains stronger on macro accuracy45.6158%. Retain all models and report tradeoffs. Per-seed metrics, sample SD and per-design changes are in results/gnn_decay_comparison.json. Reused exploratory holdouts require fresh-design confirmation.

No next experiment is launched. Finish publication and documentation before further improvement work, as requested by the user.
