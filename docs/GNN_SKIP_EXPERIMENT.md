# Endpoint feature skip experiment

Status: full 39-run CPU evaluation started; no overall improvement claim yet.

Hypothesis: concatenate the original projected endpoint embedding with its
final GraphSAGE embedding and constraint features at the prediction head,
so local structural information remains directly available after message
passing. Retain register-boundary handling and training-only target scaling.
Fixed settings: seeds 42/43/44, 200 epochs, Adam 0.001, width 64, 3 layers,
equal endpoint weighting, 12 training designs per held-out design. No
held-out early stopping, per-design hyperparameters or seed selection.

ETHMAC seed-42 pilot: MAE 0.123828 ns, RMSE 0.248254 ns, within-100ps
77.552%. Previous standardized GNN on this same fold/seed: MAE 0.261901 ns,
within-100ps 3.114%. This single previously inspected holdout is exploratory;
the other designs and seeds may not improve. More parameters and different
initialization mean this does not isolate an architectural causal effect.

The saved checkpoint reproduced predictions. Both new tests passed
(register boundary and original-feature head input), along with seven
parser tests. A post-training summary-key bug was corrected and the pilot
summary regenerated without modifying training artifacts or their hashes.
The pilot's source hash records the pre-fix runner; full runs use the fix.

Equal-weight averaging of the three existing standardized GNNs was also
evaluated across all designs. MAE was 0.217893 ns and within-100ps rate
20.151%, so it was not a clear improvement over the 28.193% mean rate of
individual standardized runs. No ensemble weights were tuned to labels.

Run/resume: `python scripts/train_gnn_skip.py`.
Outputs: `results/gnn_skip_v1/`; pilot: `results/gnn_skip_pilot/`.
The inherited aggregate tables compare against original GNN and XGBoost;
the final analysis must additionally compare against gnn_standardized_v1.
Preserve all old baselines. Report all-design metrics and seed variability
before deciding whether to adopt this candidate. Fresh untouched circuits
remain necessary for a stronger generalization claim.
