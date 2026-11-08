> Completed39runs and independently verified. Primary pooled accuracy58.1039%, +4.5227percentage points versus decay. See GNN_L1_RESULTS.md for final metrics and tradeoffs. Preparation notes below are historical.

# Fixed absolute-error loss ablation

Delayed decay completed39runs and failed to improve the primary metric:53.1952%(SD1.5102) versus best decay53.5812%(SD1.2714), -0.3861percentage points. All39models replayed and156artifact/source hashes checked. Macro accuracy40.1500% versus41.1972%. Retain original decay. Full comparison:results/gnn_late_decay_comparison.json.

The next candidate changes only the best decay runner's endpoint-weighted standardized squared-error loss to absolute-error loss. Original cosine schedule (0.001 epochs1–100 to0.0001 at200), architecture, targets, preprocessing, initialization and all39folds remain fixed. Output results/gnn_l1_v1; all13whole-design holdouts,seeds42/43/44,200epochs,4CPUthreads. No widening of100ps tolerance or held-out early stopping.

Training-only diagnosis on the existing decay seed42/AES fold:18,995training endpoints, MAE0.0280007ns, median absolute error0.0172698ns; largest10%errors contribute76.1488%of squared loss. This motivates an outlier-influence ablation, not a claim that tails cause held-out errors. Fixed L1 needs no extra threshold. Prior Huber failed on another recipe; this candidate is unproven. Reused holdouts require fresh-design confirmation.

Full training NOT started. Verify schedule/loss gradients, full oneepoch training and saved-state/preprocessing replay before launch. Compare all39 against decay,late-decay,offset,balanced,path with perseed macro/pooled MAE/RMSE/within100ps,means/sampleSD,perdesign changes and relative/percentagepoint differences. Preserve best on regression. Source frozen during sweep.
