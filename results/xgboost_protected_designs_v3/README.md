# Exploratory output specialist selection

Exploratory per-design model selection after inspecting held-out test results. Not a learned selector or validated unseen-circuit accuracy. Each model excludes its evaluated design from fitting. Original single-model baseline is reported separately.

s510 improved from 7/13 (53.8462%) to 11/13 (84.6154%); original register model retained and output specialist selected. s386 candidate did not improve and was rejected. All other designs unchanged.

Table-writing error recovered from saved checkpoints with fresh replay; no retraining.
