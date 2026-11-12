# Equal-weight feature-skip GNN ensemble

A fixed, untuned average of seeds 42/43/44 was evaluated for all 13 held-out designs (19,686 endpoints). All seed predictions were hash-verified and endpoint identities/labels matched before averaging. Each component excludes the held-out design from training.

Compared with the previous feature-skip GNN's mean across seeds:
- Within +/-0.1 ns: 29.0071% -> 20.0295%: down 8.9776 percentage points, or 30.9497% relative.
- Pooled MAE: 0.221995 -> 0.210809 ns: 5.0390% reduction.
- Ensemble macro MAE: 0.135121 ns; pooled RMSE: 0.267256 ns.

Decision: do not promote this ensemble for within-100ps accuracy. Reduced average error does not imply more endpoints meet a tight tolerance. This compares one fixed three-model ensemble to the mean performance of individual seed models, not paired independent repetitions. No weights were fitted to held-out labels, and no best seed was selected. Three model evaluations are needed; latency was not benchmarked. All results remain exploratory on previously inspected holdouts. Original models and baselines remain unchanged.
