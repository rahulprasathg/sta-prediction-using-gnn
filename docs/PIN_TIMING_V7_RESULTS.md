# Pin timing and XGBoost correction results


### Physical pin-timing correction exceeds 80% — 2026-11-04

Protected v7 measured 15,953/19,686 endpoints (81.037285%) within +/-0.1 ns of OpenSTA, versus v6 14,105/19,686 (71.649903%): +1,848. JPEG: 2,865/4,403 (65.0693%) -> 3,317/4,403 (75.3350%). Dynamic_node: 1,192/2,588 (46.0587%) -> 2,588/2,588 (100% within the tolerance, not zero numerical error). Other 11 designs exactly unchanged.

Implemented input/output pin-specific Liberty rise/fall delay and transition propagation, signal polarity, profile BUF_X1 input loading and 40ps clock slew, setup-time tables, 50ps setup uncertainty, destination-specific SPEF wire delay and output budgets. XGBoost now learns the correction to this label-free physical residual. The two fixed 300-tree local-GPU fits each exclude their evaluated design and fit preprocessing only on the other 12. No parameter sweep or holdout-label calibration. This is a physics-assisted model requiring physical circuit data, not the original netlist-only predictor. Lumped-capacitance/first-moment wire approximations remain.

Independent checkpoint replay, complete dataset hash/key/label alignment, saved-file accuracy, source hashes and unchanged-other-design checks passed. Hand-computed test verifies rise/fall polarity, input loading, setup/uncertainty/output budget and register isolation. Existing v6 and earlier results preserved. Evidence: results/xgboost_pin_timing_v1/ and results/xgboost_protected_designs_v7/. The combined configuration remains exploratory after repeated design inspection; 81.04% is measured on these 13 circuits, not independent validation of new-circuit accuracy.
