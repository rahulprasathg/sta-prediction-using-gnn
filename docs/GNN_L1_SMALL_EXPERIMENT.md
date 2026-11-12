> Completed and verified:26.8177% pooled within100ps; candidate rejected. See GNN_L1_SMALL_RESULTS.md. Preparation and launch notes below are historical.

# Fixed width-32 L1 ablation

Single change from best L1: hidden width64 to32. Same three-layer standalone GraphSAGE, features, target offset, training-only scaling, endpoint-weighted MAE, Adam without L2, and original cosine schedule. All13whole-design holdouts, seeds42/43/44,200epochs,4CPUthreads. Output results/gnn_l1_small_v1. Preserve all predecessors.

Motivation: prior training-only L1 seed42/AES check achieved95.55% within100ps on18995training endpoints, while full held-out pooled accuracy is58.10%. The gap does not establish overfitting; distribution shift or missing features can matter. L2 did not improve accuracy. Width32 is a fixed capacity ablation to test another generalization hypothesis, not a tuned choice or promised gain. Fewer parameters also reduce CPU cost.

No held-out checkpoint selection, threshold widening, best-seed choice or tree hybrid. Require all39runs, source/artifact hashes, model replay, endpoint/label alignment and train-split checks. Compare all baselines with perseed macro/pooled MAE,RMSE,within100ps,means/sampleSD,per-design changes and pp/relative gain. Reused holdouts need fresh-design confirmation. Promote only complete primary accuracy gains.

Validation passed:11,937parameters versus40,257;full training epoch with finite gradients and691endpoint model/preprocessing serialization replay. Full training not started. Run .venv/Scripts/python.exe scripts/train_gnn_l1_small.py; verify process/output and avoid duplicates. Freeze source during training.
