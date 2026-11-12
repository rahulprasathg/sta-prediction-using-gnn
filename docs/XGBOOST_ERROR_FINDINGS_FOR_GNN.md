# Historical structural XGBoost error analysis

This analysis predates inspection of main 4585f1e and does not describe latest physics-assisted XGBoost v8. See GNN_PHYSICS_EXPERIMENT.md for the current transfer of label-free physical features. Historical numbers below are retained as a structural-input control.

# XGBoost findings relevant to standalone GNN training

Current repaired datasetSHA256:7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c. The aligned comparison checks endpoint identities and exact labels across13 XGBoost holdouts and39 completed head-dropout GNN runs. It is descriptive exploratory analysis; it does not fit a calibration, oracle, blend or distillation target. The one fixed tree baseline is reused across GNN seeds, not three independent tree runs.

For dynamic_node, XGBoost scores37.9443585781% within±100ps, MAE0.1649307773ns. Head dropout averages5.5770221535%, MAE0.4288955045ns. Depending on seed,946–959 endpoints are within100ps for XGBoost but outside for the GNN. Both models miss1474–1516 endpoints. These results show both complementary and shared errors; feature gain/correlation do not prove a cause.

The XGBoost model trained without dynamic_node prioritizes logic_depth, upstream2hopNAND2/BUF counts, known output delay, register cell type, upstream maximum data fanout and MUX2 counts. These are available input features, but their representation/use differs between a tree and the GNN. This supports testing richer structural message aggregation while keeping a standalone GNN. No dynamic_node label is used to train its held-out GNN models or select checkpoints.

Historical electrical findings include78 capacitance and531 slew violations for the original dynamic_node netlist. Current data come from the accepted repaired benchmark netlist. All2588 current endpoint identities and slack values match the saved repaired OpenSTA check records exactly after seconds×1e9 conversion. No new label or unit mismatch was found. The repaired electrical report has no reported entries. Known endpoint-output-delay subtraction is already included in current GNN preprocessing; repeating that fix is not a new experiment.

Remaining feature limitation: fanout and path proxies are structural, not actual capacitance, slew, Liberty cell-arc delay or wire RC. A future electrical-feature experiment would require label-independent extraction, a separately versioned feature dataset and controlled reevaluation. It must not silently replace current labels or invalidate completed comparisons.

Reproduce in the preserved CPU environment (XGBoost3.4.1): .venv/Scripts/python.exe scripts/analyze_xgboost_gnn_errors.py. It does not retrain either method or change any environment, model or dataset. Full per-design/per-seed overlap and subgroups: outputs/xgboost_gnn_error_analysis.json. Model-change rationale uses target-excluded tree training and the target-excluded neighbor diagnostic; dynamic_node outcomes are reported descriptively, not used for fitting.
