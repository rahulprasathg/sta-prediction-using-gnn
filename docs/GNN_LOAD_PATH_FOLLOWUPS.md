# Load-path follow-up experiments

The existing 90/10 load-path blend retains the highest mean pooled accuracy (65.6998% within +/-0.1 ns, MAE 0.12234 ns). Each candidate used the same 13 design holdouts, 19,686 endpoints, and frozen hybrid seeds 42/43/44. The endpoint tree was fit solely on the other 12 designs. All four results are reported in evaluation order.

| Variant | Within tolerance (%) | Change (points) | Relative change (%) | Pooled MAE (ns) |
|---|---:|---:|---:|---:|
| Gate-family path counts | 62.89 | -2.81 | -4.27 | 0.13439 |
| Paths separated by launch class | 49.98 | -15.72 | -23.92 | 0.15580 |
| Square-root design weighting | 65.45 | -0.25 | -0.37 | 0.13244 |
| Depth-six endpoint trees | 63.61 | -2.09 | -3.19 | 0.13893 |

Gate-family counts and separate register/non-register launch classes add path descriptors. Square-root weighting reduces large designs’ influence during fitting. Depth-six trees increase tree capacity from depth four. The latter three are exploratory follow-ups after inspecting preceding outcomes. No candidate replaces the previous blend on the stated accuracy metric. Each result directory includes protocol, all tree models, predictions, fold metrics, and three-seed comparisons.
