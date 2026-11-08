# Fixed late learning-rate decay

Balanced loss completed all 39 runs; 39 models replayed, 156 artifact hashes and training source hashes verified, labels and endpoint identities aligned. Pooled within100ps mean 52.4569%, sample SD10.3731, versus output-offset52.6753%, SD1.6754: -0.2184 percentage points/-0.4147% relative. Macro accuracy improves39.8554% to45.6158%; pooled MAE/RMSE improve to0.181112/0.287941ns. This is a tradeoff, not a primary-accuracy promotion. Keep both; output-offset remains primary-metric leader. Full metrics in results/gnn_balanced_comparison.json.

Next candidate scripts/train_gnn_decay.py starts from the output-offset runner and endpoint-weighted MSE. Only optimizer learning rate changes: Adam0.001 for epochs1-100, then fixed cosine decay to0.0001 at epoch200. Epoch determines learning rate directly, so checkpoint resume follows exactly the same schedule. Initialization, architecture, targets, train-only preprocessing, CPU4threads, seeds42/43/44 and all13whole-design holdouts are unchanged. Save final epoch only; no validation/test-selected checkpoint or seed.

Motivation: training-only histories exhibit late loss fluctuations (for example output-offset seed42/gcd last40 training MSE ranges0.02069–0.06409, seed44/s298 ends0.03264 versus last40 minimum0.02071). This motivates testing smaller final updates, not a claim of better generalization. No held-out labels select schedule values. These designs have been repeatedly inspected; fresh-design confirmation is required.

Output: results/gnn_decay_v1. Full39-run evaluation has NOT started. Compare aligned predictions against output-offset, balanced and path with per-seed macro/pooled MAE,RMSE,within100ps, mean/sampleSD and per-design changes. Never widen tolerance or promote partial folds.
