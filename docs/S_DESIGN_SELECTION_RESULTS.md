# Exploratory s-design comparison

Exploratory per-design model selection after inspecting held-out test results. Not a learned selector or validated unseen-circuit accuracy. Each model excludes its evaluated design from fitting. Original single-model baseline is reported separately.

Fixed s510 recipe applied to s298, s344, s386 and s400. s510 checkpoint reused.

| Design | Best existing % | Candidate % | Retained % |
|---|---:|---:|---:|
| s298 | 60.00 | 100.00 | 100.00 |
| s344 | 100.00 | 100.00 | 100.00 |
| s386 | 46.15 | 46.15 | 46.15 |
| s400 | 59.26 | 100.00 | 100.00 |
| s510 | 38.46 | 53.85 | 53.85 |

Original uniform baseline: 64.685563%.

Assembled selection: 65.985980% on 19,686 endpoints.

GCD/FIFO unchanged. All selected checkpoint replays and label alignment passed. Existing models preserved.

Artifacts: results/xgboost_protected_designs_v2/ contains the model manifest, predictions, fold metrics and summary. New four-fold experiment and source snapshot: results/xgboost_s_design_launch_v1/. s510 reused from results/xgboost_s510_launch_v1/. All files remain local until explicitly committed.


## 2026-11-03 - output specialist selection v3

- Fixed output-only regressors trained on 706 output endpoints from 12 other designs for each of s386 and s510; existing register predictions preserved.
- s510 improved 7/13 (53.8462%) -> 11/13 (84.6154%), MAE 0.0835985 -> 0.0451503 ns. s386 stayed 6/13 (46.1538%) with worse MAE; candidate rejected.
- Saved results/xgboost_protected_designs_v3/: exploratory retrospective overall selection 66.006299% within 100 ps, versus v2 65.985980%; not validated unseen-circuit accuracy.
- Other design predictions and source files unchanged, including GCD 86.7925%, FIFO 63.9854%, s298/s344/s400 100%.
- Source checkpoints replayed before training; specialists replayed after saving and during report recovery. Duplicate endpoints keyword affected only final table writing; repaired from saved predictions without retraining. See results/xgboost_s_output_specialists_v1/report_recovery.json.
- Sources and results remain local/uncommitted. Existing model files preserved.


## 2026-11-03 - AES holdout launch features, protected selection v4

- Returned explicitly to design-excluded evaluation. One fixed physical+launch candidate trained on the 12 non-AES designs; same recipe/settings as s510 and s-design batch, no AES label fitting or early stopping.
- AES: 277/691 (40.086831%) -> 416/691 (60.202605%), net +139 correct endpoints. MAE 0.132945 -> 0.0734065 ns. Gained 242 hits, lost 103.
- Same full 19,686-endpoint comparison: 12,994 correct (66.006299%) -> 13,133 correct (66.712384%). Every non-AES prediction exactly unchanged, including GCD/FIFO and earlier s-design gains.
- Saved results/xgboost_protected_designs_v4/ (model manifest, full predictions, per-design before/after table, summary). Experiment and source snapshot: results/xgboost_aes_launch_v1/.
- Physical control and candidate checkpoint replays passed, labels aligned, source hashes and prior model manifests verified. Original model files preserved.
- Per-design selection remains exploratory because holdout results have informed development. The separate all-design TRAINING results were not used in this update.
