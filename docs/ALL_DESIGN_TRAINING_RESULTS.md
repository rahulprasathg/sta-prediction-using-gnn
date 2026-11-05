## 2026-11-03 - separate all-design TRAINING accuracy comparison

- User explicitly switched to training-set accuracy. Two fixed GPU models fit all 13 designs/all 19,686 endpoints; same 300-tree depth-4 configuration, original features versus original plus GCD physical/SPEF feature recipe.
- IN-SAMPLE accuracy within 100 ps: original features 94.554506%; physical features 97.292492%.
- AES: 671/691 (97.105644%) -> 681/691 (98.552822%). UART regressed 88/94 -> 86/94; all other design hit counts improved or tied.
- Per user rule, retained physical model only for AES and original all-design training model for every other design. Selected TRAINING accuracy: 94.605303%. Both full models saved for comparison.
- Artifact folder: results/xgboost_all_design_training_v1/ with explicit training-set protocol/manifest, predictions, per-design metrics, source snapshot, models and shared preprocessing. Both checkpoints replayed; all labels aligned; earlier artifacts hash-unchanged.
- These are training scores, not comparable estimates of generalization to the 64.685563% original holdout baseline or 66.006299% retrospective per-design configuration. Those previous models/results remain intact. No holdout preprocessing guard modified.
