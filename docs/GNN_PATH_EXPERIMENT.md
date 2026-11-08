# Standalone path-augmented GNN
Status: completed all 39 runs. Mean pooled within-100ps accuracy is 50.5706% (sample SD 6.1161 points). All saved models replayed and artifact hashes verified. See GNN_CYCLE_RESULTS.md and results/gnn_cycle_comparison.json for the full comparison and per-design regressions.

Adds two label-independent register-bounded longest-path load proxies to the neural prediction head's constraint inputs. Features are standardized using only the 12 training designs. The model remains entirely neural: no tree predictions, blending, or teacher labels.

Fixed comparison: all 13 whole-design holdouts, seeds 42/43/44, 200 epochs, 4 CPU threads, Adam 0.001, endpoint-weighted standardized MSE. Same width-64 three-layer feature-skip GraphSAGE; constraint input expands from 3 to 5. Register launch/capture boundaries are preserved. All original experiments remain unchanged.

Previous standalone skip-GNN mean pooled within-100ps rate: 29.00707779%. Report all seeds, macro and pooled MAE/RMSE/within-100ps, variability, percentage-point change and relative percentage change. Comparisons include skip GNN, standardized GNN, original GNN and XGBoost. Repeated exploratory use of these 13 designs means new-design validation is still needed.

Validation: 11 unit tests passed, including path register-boundary and drive-strength checks. A one-epoch smoke run successfully saved/reloaded its checkpoint and generated aligned five-model comparisons; smoke performance is not an evaluation result.

Run: .venv/Scripts/python.exe scripts/train_gnn_path.py
Outputs: results/gnn_path_v1; log: outputs/gnn-path-run.log.
Resumption checks configuration and completed artifact hashes; every-20-epoch checkpoints. Do not alter source during the sweep. Publish completed artifacts excluding resume files and smoke outputs.
