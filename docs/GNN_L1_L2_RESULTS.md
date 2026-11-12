# Completed L1+L2 evaluation

All 39 runs completed; independent verification replayed every saved model, checked 156 artifact hashes and source hashes, verified training splits and aligned endpoint IDs and labels.

Mean pooled within100ps:57.6501% (sample SD2.49790), versus L1 58.1039% (SD1.34965). Change:-0.4538 percentage points/-0.7810% relative. Macro accuracy48.9491% versus50.0604%. Keep L1 as primary-metric leader.

Pooled MAE0.179702ns (worse than L1 0.178458), pooled RMSE0.301024ns (better than0.302611). Macro MAE0.156313ns and RMSE0.202117ns improve slightly. Preserve the tradeoffs and all per-design regressions. Full per-seed macro/pooled metrics, sample SD and per-design comparisons are in results/gnn_l1_l2_comparison.json; reproduce with scripts/analyze_gnn_l1_l2.py.

All designs are repeatedly inspected exploratory holdouts; fresh-design confirmation is required. No next experiment has been launched.

