# Endpoint trees with a graph correction

On 13 whole-design holdouts (19,686 endpoints), use 90% of the shared endpoint-only tree prediction and 10% of the frozen boosted-GNN hybrid prediction. Each component excludes the held-out design during fitting. Apply identical weights to every endpoint, design and seed.

The first variant used separate register and output trees. Specialists alone scored 57.62% within 100 ps. With the 10% hybrid contribution they scored 58.96% on average. After inspecting these results, a follow-up used the same weight with the stronger shared endpoint tree. All three seeds scored 63.47%, 60.68%, and 63.24%, respectively. The average of 62.46% improves by 26.18 percentage points (72.15% relative) over the prior hybrid's 36.28%. The matched shared-tree control scored 60.54%, a difference of 1.92 points. Historical XGBoost scored 60.69%. Mean pooled MAE is 0.149810 ns.

This is a tree-dominated hybrid. Previously inspected holdouts informed development. New circuits are needed to test whether the gain carries over. All seed-level results are reported. No seed-specific weight fitting.

Run scripts/train_endpoint_specialists.py and then scripts/evaluate_shared_tree_blend.py. The existing results/gnn_boosted_readout_v1 files supply the held-out component predictions. Results, prediction components, specialist weights and schemas are in results/endpoint_specialists_v1.
