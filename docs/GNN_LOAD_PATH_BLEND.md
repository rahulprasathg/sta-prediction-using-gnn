# Load-path feature evaluation

On 13 whole-design holdouts and 19,686 endpoints, adding two deterministic upstream path features to the shared squared-error endpoint tree increased the 90/10 blend's mean within-100ps rate from 62.4623% to 65.6998%. This is 3.2375 percentage points or 5.1831% relative. Seed results were 65.07, 66.52, 65.51%. Pooled MAE fell from 0.149810 to 0.122335 ns. The augmented tree alone scored 64.6856%.

The path features accumulate dimensionless fanout/drive-strength costs along the longest upstream paths, with separate launch and capture handling at registers. They require the graph, cell names and connectivity only. They are proxies rather than timing measurements. Each held-out design was excluded from fitting. The blend retains its 10% contribution from the previous boosted-GNN component. The original fixed absolute-error tree-loss experiment averaged 58.4459% and was rejected. The path-feature candidate was evaluated as a follow-up after inspecting that result. Repeated use of these 13 designs makes the result exploratory.

Run scripts/train_absolute_tree_blend.py and scripts/train_load_path_blend.py using the project Python environment. Each experiment saves parameters, tree weights, endpoint predictions, per-design metrics and pooled metrics.
