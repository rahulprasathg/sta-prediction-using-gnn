# Completed CPU GNN evaluation

All 39 runs completed: 13 designs, seeds 42/43/44, 200 epochs. All saved-fold artifact hashes verified; every fold passed checkpoint prediction replay. No seed selected as best.

Across seeds, standardized GNN pooled MAE averages 0.227384 ns versus original 0.375447 ns (39.4% lower). Within +/-0.1 ns averages 28.193% versus 15.881%. XGBoost remains stronger: pooled MAE 0.151010 ns, within tolerance 60.693%.

Per-seed results and variability are in results/gnn_standardized_v1/aggregate_comparison.csv and seed_summary.csv. Full fold comparisons, models, preprocessing, predictions, training histories and hashes are included. Existing original baselines remain unchanged.

This is exploratory: prior holdout inspection influenced development; original GNN ran on GPU and the candidate on CPU. Target scaling and feature preprocessing were fitted only on training designs. No held-out early stopping or per-design tuning. No timing violations are present in the dataset. Seed variability remains substantial; this is not an OpenSTA replacement.
