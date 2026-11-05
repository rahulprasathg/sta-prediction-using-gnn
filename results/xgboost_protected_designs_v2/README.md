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
