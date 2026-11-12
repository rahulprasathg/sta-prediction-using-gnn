# GNN training-duration experiment

Baseline: commit c88ac56. Existing data, model checkpoints and results remain intact.

For every outer leave-one-design-out fold, shuffle the 12 remaining design names
using Python random.Random(20261030), then assign positions k::3 to inner fold k.
Each of three inner runs trains on eight designs and validates on four.
Fit preprocessing on only the eight training designs. Use seed 42 for selection.
Train through 800 epochs and evaluate candidates 100, 200, 400 and 800.
Select the candidate with the smallest mean per-design validation MAE across all
12 validation designs; break ties by shorter training duration.

Refit fresh preprocessing on all 12 outer-training designs and train fresh models
for seeds 42, 43 and 44 for the selected epoch count. Only then evaluate the outer
test design. No selection from outer test errors or per-test best-seed selection.
Keep the original GraphSAGE architecture, residual target, Adam learning rate
0.001, equal endpoint loss weighting and one optimizer update per epoch.

Cache prepared tensors on the local GPU for this experiment. Training runtime is
not directly comparable with v1's transfer-inclusive runtime. No inference speed
claim is made. CUDA deterministic algorithms are not enforced; record seeds.

Save inner scores, epoch selections, all refits, hashes, predictions and metrics
under results/gnn_validated_v2. Report macro and pooled errors across seeds and
compare against both v1 and the fixed residual XGBoost baseline. Improvement is
not guaranteed. Report all results even if validation-selected training is worse.
All results remain exploratory: the same outer-design results were inspected
previously. Violation recall remains unassessed with all-positive repaired labels.
