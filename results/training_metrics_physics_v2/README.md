Correct physics-assisted GNN training evaluation. Each of 39 frozen checkpoints evaluated on its own 12 training designs; 708,696 repeated checkpoint-endpoint predictions across 19,686 unique endpoints, not ensemble inference. XGBoost is the frozen 13-design deployment model. No retraining. No actual training timing violations exist, so these confusion matrices show safe-endpoint predictions only. The earlier training_metrics_v1 directory evaluates the older structural GNN. See training_accuracy.csv, metrics_per_design.csv and metrics_per_gnn_checkpoint.csv. External results are in ../physics_gnn_external_v2/.

## Training accuracy

| Model | Within ±0.1 ns | R² | Median absolute error ns |
|---|---:|---:|---:|
| GNN checkpoints | 99.893607% | 0.999998 | 0.005272 |
| XGBoost | 99.989840% | 0.999999 | 0.004625 |

![Training R² and median error](training_r2_median.png)

![Training confusion matrices](training_confusion_matrices.png)

Full GNN predictions are losslessly compressed as gnn_checkpoint_training_predictions.csv.gz; decompress with Python gzip or gunzip.
