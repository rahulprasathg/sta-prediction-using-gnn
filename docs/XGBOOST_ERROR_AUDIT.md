# Standalone XGBoost baseline audit — 31 October 2026

Issue: #2. Deadline: 13 November. Objective: 90% within ±0.1 ns, independently for standalone XGBoost. No claim of achieving that objective.

## Source and checks
Pinned collaborator commit: fe71b728940dc58a780dace0583abb31bee2e6e8 (PR #1).
Source: results/load_path_blend_v1/*_predictions.csv, column load_path_tree, not hybrid predictions.
Repaired endpoint SHA-256: 7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c.
Verified all 13 designs and 19,686 endpoints, unique identity joins, label equality within 1e-9 ns, finite predictions, and agreement with published accuracy and MAE within 1e-9.
CSV inputs were retrieved through the GitHub connector at the pinned commit after WSL Git fetch stalled. The audit ran using /home/rahul/fyp/venv/bin/python with --predictions-dir pointing to those downloaded CSVs and results.json.
This is independent rescoring of saved predictions, not training reproduction or checkpoint replay.

## Measured results
- Hits: 12,734; misses: 6,952.
- Within ±0.1 ns: 64.685563%.
- Pooled MAE: 0.122459140 ns; signed bias: +0.043098571 ns (prediction minus actual slack).
- At least 17,718 hits are needed for 90% on this dataset: 4,984 additional net hits.
- Registers: 66.394350%, 6,376 misses.
- Outputs: 19.214586%, 576 misses.
- Fixing all output misses while preserving every existing hit would reach only 67.6115%; this is a diagnostic upper bound for output-only changes, not a forecast.

| Design | Endpoints | Misses | Within tolerance % |
|---|---:|---:|---:|
| jpeg | 4403 | 2510 | 42.9934 |
| ethmac | 10629 | 1941 | 81.7386 |
| dynamic_node | 2588 | 1396 | 46.0587 |
| fifo | 1094 | 548 | 49.9086 |
| aes | 691 | 443 | 35.8900 |
| gcd | 53 | 46 | 13.2075 |
| s344 | 26 | 13 | 50.0000 |
| spi | 35 | 13 | 62.8571 |
| s400 | 27 | 11 | 59.2593 |
| s510 | 13 | 8 | 38.4615 |
| s298 | 20 | 8 | 60.0000 |
| uart | 94 | 8 | 91.4894 |
| s386 | 13 | 7 | 46.1538 |

JPEG, ETHMAC and dynamic_node account for 5,847/6,952 misses (84.1%). These counts reflect circuit sizes and do not justify dropping other designs.
3,765 misses have absolute error in (0.1, 0.2] ns; 2,114 in (0.2, 0.5]; 1,072 in (0.5, 1]; one above 1 ns.
DFFR/DFFS endpoint categories show lower hit rates, but design and cell-family effects are confounded; no causal conclusion is warranted.

## Next experiment gate
Before more training, inspect whether richer Liberty-derived electrical/path information can distinguish the register-path misses. Existing path-family counts, launch-class paths, weighting, deeper trees and specialist experiments in PR #1 should not be repeated blindly.
Define an input feature hypothesis and inner-validation selection procedure before evaluating another outer-fold candidate. Never fit design-specific offsets using these held-out errors.
The current data remain exploratory because these holdouts have been inspected repeatedly. Reserve new circuits before final testing.

## Reproduce
If the pinned commit exists in the local object database:
```sh
venv/bin/python scripts/audit_xgboost_load_path.py --repo-root /home/rahul/fyp
```
Alternatively provide --predictions-dir containing the 13 pinned CSV files plus results.json. That mode checks labels and published metrics, but source provenance depends on obtaining the inputs from the specified commit.
Original models, datasets and collaborator branch were unchanged. Rejected local GNN validated-v2 artifacts are excluded from this milestone.
