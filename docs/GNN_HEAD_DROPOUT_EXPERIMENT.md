# Fixed head-dropout experiment

Prepared, tested and frozen before full evaluation. The single neural change is nn.Dropout(p=0.10) between the prediction-head LeakyReLU activation and final linear layer. Baseline modules are reused, so parameter count, dimensions and seeded initial weights are identical. Dropout is active only during training. All graph layers, register boundaries, endpoint skip, path features, output-delay subtraction, training-only scalers, standardized L1 loss, Adam defaults, schedule, seeds and 200-epoch budget are unchanged.

Focus requested by the user: improve dynamic_node. Its verified mean within ±100 ps is 6.285419887% for the best CPU LeakyReLU model and 5.551262236% for the controlled GPU baseline. This candidate must still complete all 39 runs and report every circuit, pooled/macro metrics, all seeds and regressions. No favorable design/seed selection or tolerance change. CPU and GPU baselines remain preserved.

## Training-only rationale

The target-safe diagnostic deletes dynamic_node before tensorization, fitting, training or internal validation. Of the remaining 12 designs, lexicographic first/last (aes, uart) are internal validation; the other ten train the unchanged baseline for 200 epochs. Preprocessing and target normalization use only those ten. Training pooled MAE is 0.029523284 ns versus internal-validation 0.107488173 ns. This gap motivates a modest fixed regularizer, although design shift may also contribute and dropout is not guaranteed to help. The probability 0.10 is fixed once; no grid search, held-out calibration, early stopping or candidate accuracy selection.

An earlier AES-excluded training-only diagnostic used dynamic_node/uart internally: training MAE 0.029649943 ns versus internal-validation 0.445159938 ns. It is contextual exploratory evidence, not a fresh generalization test. The dynamic_node-excluded diagnostic is the target-safe rationale. Its report records source/data identities, fitted preprocessing, weights, history, environment, runtime and peak GPU memory. The earlier auxiliary diagnostic did not record peak VRAM; that limitation is explicit. Both artifacts are preserved.

## Validation and freeze

Exact baseline/candidate seeded-parameter and eval-output equivalence passed. Three warm-up plus five timed training epochs have finite losses and all gradients. Candidate GPU epoch time is 0.10741576 s on the AES-excluded smoke workload; estimated 39×200 training time is 837.842928 s (13.96 min) before preprocessing/checkpoint/inference/verification overhead. This estimate is not an accuracy result or a cross-workload speedup. Stochastic serialized optimizer/RNG resume at the synthetic schedule boundary 100→101 passed (maximum parameter difference 7.45e-9); CPU saved-model/preprocessing replay maximum error is 1.1921e-7 ns. See outputs/head_dropout_smoke/validation.json.

The fixed configuration is configs/gnn_head_dropout_gpu_v1.json. Full training creates fresh models per seed/fold, never reuses diagnostic/smoke weights, and fits all preprocessing only on that fold's 12 training designs. The dynamic_node held-out labels are not used in its three training runs or checkpoint selection. Complete and independently verify all 39 runs before another candidate. The independent verifier compares both the controlled GPU method and the strongest completed CPU model.
