# GNN comparison protocol

## Dataset and baseline
- Use the 13 accepted repaired designs and all 19,686 labeled endpoints.
- Dataset: data/repaired_v1/endpoints.csv.
- Expected SHA-256:
  7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c
- Baseline: results/xgboost_residual_v1/.
- Preserve the accepted netlists, labels, and existing baseline results.

## Target and splits
- Predict residual = clock_period_ns - slack_ns.
- Reconstruct slack = clock_period_ns - predicted_residual.
- Evaluate all 13 leave-one-design-out folds.
- Fit category encoding and numerical scaling only on training designs.
- Never use held-out labels for preprocessing, early stopping, or selection.
- Give each labeled endpoint equal weight in the training objective.
- Results remain exploratory because prior holdout inspection informed development.

## Initial GNN
- Directed GraphSAGE with three message-passing layers, width 64.
- Use structural features for every node.
- Supply endpoint constraint features to the prediction head.
- Exclude slack, STA arrival/required times, identifiers, and clock names
  from model inputs.
- Preserve nodes, including unlabeled nodes and constant outputs.
- Build data edges from accepted netlists using the existing pin rules:
  retain register D connections; exclude register clock/reset connections.
- When a register sends messages, use its initial structural embedding,
  rather than an embedding containing its input-cone information.
  Its receiving embedding is still used to predict its endpoint target.
- Compute loss only at validated labeled endpoints.
- No prediction clipping.

## Training
- Use the local RTX 4050.
- Initial fixed configuration: Adam, learning rate 0.001, 200 epochs,
  no early stopping, seeds 42, 43, and 44.
- Accumulate endpoint squared-error sums across training designs,
  normalize by the total training endpoint count, then update once per epoch.
- Run dataset checks and a small GPU smoke test before full training.
- Record any configuration changes and their reasons before comparison;
  do not select configurations separately for held-out designs.

## Evaluation and saved evidence
- Match predictions by design and node; verify label and dataset equality.
- Report per-design MAE, RMSE, p95 and maximum absolute error.
- Report macro MAE and pooled MAE/RMSE for each seed, plus seed variability.
- Save predictions, preprocessing, checkpoints, configuration, hashes,
  package versions, training time, and peak GPU memory.
- Benchmark both the residual XGBoost baseline and GNN with warm-ups,
  repeated measurements, and explicit timing boundaries.
- Include device transfers and slack reconstruction consistently.
- Report preprocessing separately where the two pipelines differ.
- Do not claim end-to-end STA speedup without measuring the full pipeline.
- Repaired labels contain no violations: violation recall is undefined.