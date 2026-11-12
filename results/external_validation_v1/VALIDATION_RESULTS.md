# Current six-circuit evaluation

The current GNN results and figures are in [the corrected evaluation report](../physics_gnn_external_v2/README.md).

| Model | Within ±0.1 ns | Within ±0.2 ns | R² | Median absolute error (ns) |
|---|---:|---:|---:|---:|
| GNN | 84.6830% | 99.3279% | 0.998185 | 0.041256 |
| XGBoost | 65.2838% | 88.6990% | 0.994879 | 0.030222 |

![Accuracy comparison](../physics_gnn_external_v2/ieee_accuracy_table.png)

See [training results](../training_metrics_physics_v2/README.md). This folder retains shared circuit preparation, physical features, XGBoost predictions and OpenSTA reference evidence used in the current evaluation.
