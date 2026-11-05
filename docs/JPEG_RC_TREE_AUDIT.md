## 2026-11-04 - JPEG RC-tree diagnostic and rejected candidate

- Audit of all 19,686 accepted STA paths isolated severe lumped sum(R)*total(C) wire-delay overestimation: median signed JPEG wire excess 0.961407 ns, versus 0.183462 ns for the other 12 designs. JPEG median cell proxy excess 0.156420 ns; median alternative-path excess essentially zero.
- Implemented label-free grounded RC-tree Elmore with explicit pin caps; tests cover series/parallel branch loads, units, self-resistors and cycle rejection. No STA timing quantities used in predictor inputs.
- Prespecified feature gate passed: median absolute same-path wire proxy error dropped JPEG 0.961407 -> 0.117035 ns and other 12 designs 0.183462 -> 0.022247 ns. Exact sink-path diagnostic error was 0.005123 ns on JPEG; model feature still uses maximum sink delay per source.
- One fixed JPEG-excluded GPU fit then scored 1,535/4,403 = 34.862594%, below retained 1,893/4,403 = 42.993414%; candidate rejected. Candidate-only aggregate would be 64.893833%, NOT retained.
- Retained all-design accuracy remains 13,133/19,686 = 66.712384%. All accepted predictions/models untouched; all earlier gains retained. Correct feature physics did not suffice to improve the learned predictor.
- Audit artifacts: results/path_proxy_audit_v1/ (DIAGNOSTIC_ONLY files must never be model inputs). Correction/experiment/source: results/xgboost_jpeg_elmore_v1/. Saved all-design retained table. Prior exploratory holdout-selection limitations remain; no training accuracy mixed in.
