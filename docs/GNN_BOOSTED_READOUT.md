# CPU GNN with boosted readout

Frozen feature-skip GNNs provide their last hidden endpoint representations to a 300-tree XGBoost regressor alongside the original encoded endpoint features and constraints. The control uses the identical tree configuration and endpoint features alone. For every design, the GNN checkpoint, preprocessing and tree fitting exclude the held-out design. All three GNN seeds are included.

Across 13 holdouts and 19,686 endpoints, within-100ps accuracy averaged 36.285% (seeds 42/43/44: 30.43, 25.24, 53.19%). Against the retained single GNN mean of 29.007%, the gain was 7.28 percentage points or 25.09% relative. Previous rejected equal-weight ensemble: 20.029%. Mean pooled MAE: 0.203201 ns. Mean macro MAE: 0.150852 ns. Mean pooled RMSE: 0.285345 ns.

Endpoint-only control accuracy was 60.540%, versus 60.693% for the historical XGBoost baseline. Adding graph features to the boosted readout worsened this control. The hybrid score cannot be attributed to improved graph representations. These are exploratory, previously inspected design holdouts.

Run python scripts/train_boosted_readout.py from the project environment. Per-design prediction CSVs and UBJ tree weights are under results/gnn_boosted_readout_v1; hybrid inference additionally uses the corresponding existing feature-skip checkpoint and preprocessing.
