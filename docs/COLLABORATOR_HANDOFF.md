# Collaborator handoff

Updated 2026-11-10. Existing automation remains paused.

## Best completed models

Strongest overall mean pooled result: head-dropout GraphSAGE, results/gnn_head_dropout_gpu_v1, source 486c547ca650356869fb120505e7626188374d35. All 39 GPU runs completed and independently verified. Mean pooled within100ps 59.2807071015% (SD 2.4130266189), +0.7043922923 points / +1.2025206683% relative versus CPU LeakyReLU. Pooled MAE 0.1700581334 ns; RMSE 0.2806238971 ns. Preserve this model and every CPU baseline. The small gain is exploratory.

The dynamic_node goal remains unmet: dropout 5.5770221535% versus CPU LeakyReLU 6.2854198867%, a −0.7083977331-point regression. CPU LeakyReLU remains the target reference. Complete target/per-seed/all-circuit results are in results/gnn_head_dropout_dynamic_node.json, results/gnn_head_dropout_circuit_accuracy.csv and docs/GNN_HEAD_DROPOUT_RESULTS.md. No new neural candidate is prepared or running.

Previous CPU best: LeakyReLU L1 standalone GraphSAGE, results/gnn_l1_leaky_v1. All 39 CPU runs independently reverified locally on 2026-11-10, including 156 artifact hashes, original source hashes, refitted training-only preprocessing, endpoint/label alignment, histories and model replay. All seven original sources match published commit e79555b346638b66f63ea6317997631fcdab954b byte-for-byte. Full verification: outputs/cpu_leaky_verified_20261110.json.

Mean pooled within ±0.1 ns: 58.5763148092%, sample SD 1.7978328052 percentage points. Macro within100ps: 51.3303923554%. Pooled MAE 0.1774635007 ns; pooled RMSE 0.2950410084 ns. Compared with preceding L1: +0.4724169461 points / +0.8130555151% relative. gcd, jpeg and spi regressed; preserve both completed models. No statistical significance or unseen-design generalization is established.

## Current GPU work

Completed and verified: separate CUDA runner, project lock, process/result/RAM/VRAM preflight, optimizer and Python/NumPy/CPU/CUDA RNG resume, full-graph CPU/GPU benchmark, portable inference and independent complete-evaluation verifier. Separate GPU environment: C:\Users\nikhi\Documents\Codex\gpu\sta; torch 2.9.1+cu126, PyG 2.8.1, Python 3.12.13. All 42 packages are pinned with wheel hashes; clean-install resolution/hash verification and pip check pass. CPU environment and completed CPU artifacts remain intact.

Measured four-thread epoch time: CPU 0.60747706 s, GPU 0.10561068 s (5.7520×). GPU peak allocated 282.322 MiB, reserved 386 MiB. Training-only 39×200 estimate is 13.73 minutes; allow preprocessing, serialization and verification overhead. Finite losses/gradients, portable inference and serialized resume across epoch 100→101 passed. Maximum resumed parameter difference 7.45e-9; CPU artifact CUDA inference replay error ≤2.3842e-7 ns. See outputs/gpu_validation.json and docs/GPU_SETUP.md.

Completed and independently verified: all 39 controlled GPU baseline runs, source d0b7cf33a0c7f8802c4fbe9c2da9376066e08803, results/gnn_l1_leaky_gpu_v1. GPU pooled within100ps 57.7533949677% (sample SD 2.6086410687), versus CPU 58.5763148092%: −0.8229198415 points / −1.4048678962% relative. Pooled MAE 0.1798565040 ns; RMSE 0.2974178199 ns. CPU LeakyReLU remains strongest. All 39 model replays, 156 artifact checks, source hashes, train-only scaler refits, target standardization, splits, endpoint identities, labels and 200-epoch schedules passed. See docs/GNN_L1_LEAKY_GPU_RESULTS.md and results/gnn_l1_leaky_gpu_comparison.json. The complete baseline is published and remote-verified in ab00f7cf8d02426f4f583ab5d6ccc37de51948c9. Completed and independently verified: fixed 10% head dropout, frozen config configs/gnn_head_dropout_gpu_v1.json, source 486c547ca650356869fb120505e7626188374d35, output results/gnn_head_dropout_gpu_v1. Focus: dynamic_node, while still evaluating all 39 runs. See docs/GNN_HEAD_DROPOUT_EXPERIMENT.md. Reserve genuinely unseen designs for final confirmation.

## Reproduction

Install a separate GPU environment using docs/GPU_SETUP.md. The eventual GPU baseline command requires the exact published setup commit; the command below pins the verified training source commit. Use that same commit and source files for every resume. Resume uses the same command and source commit, and refuses mismatched configuration. The runner rejects incomplete protocols and overlapping Python training jobs.

~~~powershell
Set-Location 'C:\Users\nikhi\Documents\Codex\2026-10-30\github-plugin-github-openai-curated-remote\work\sta-prediction-using-gnn-complete'
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/validate_gpu.py --output outputs/gpu_validation.json
# Launch/resume the controlled baseline (validation and runtime estimate passed):
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/train_gnn_l1_leaky_gpu.py --device cuda --threads 4 --epochs 200 --source-commit d0b7cf33a0c7f8802c4fbe9c2da9376066e08803 --output results/gnn_l1_leaky_gpu_v1
# Only after all 39 folds complete:
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/verify_gpu_experiment.py --results results/gnn_l1_leaky_gpu_v1 --report results/gnn_l1_leaky_gpu_comparison.json
~~~

The agent shell's PowerShell CET failure persists; cmd.exe and project Python work. psutil can inspect command lines despite tasklist/WMI access denial. No system settings were changed. Keep the laptop awake and plugged in for local training.

## Small inference example

From the repository root with the CPU environment or the verified GPU environment, use:

~~~powershell
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/infer_leaky_gpu.py --model-dir results/gnn_l1_leaky_v1/seed_42/gcd --design gcd --device cpu --limit 3
~~~

Expected node/predicted_slack_ns pairs (CPU float32, allow 1e-5 ns numerical replay tolerance): _770_: 1.4008341431617737; _771_: 1.3094559907913208; _772_: 1.349118947982788. Scoring always uses ±0.1 ns; replay tolerance is separate. Artifacts are in Git on the experiment branch; clone that branch to obtain weights and preprocessing. Never load untrusted joblib artifacts.

## Weighting and verification

Pooled metrics give equal weight to every endpoint within each seed (19,686 total). Macro metrics are arithmetic means of the 13 design metrics, including each design RMSE. Final mean and sample SD weight the three seeds equally. Verification reconstructs all six metrics from predictions and requires every expected run, source/artifact hashes, finite values, exact 200-epoch histories/schedule and training/holdout exclusion.


Installation update: the original long project-local .venv-gpu path failed while extracting setuptools with Windows long paths disabled. That partial GPU environment is retained, unused. The separate GPU environment now uses the shorter user-scoped path C:\Users\nikhi\Documents\Codex\gpu\sta. No registry, driver or power-setting changes were made. Companion wheels downloaded successfully.


The GPU baseline was interrupted after 32 complete folds and seed44/s298 epoch100, then resumed without duplicate training. All final histories have 200 epochs. Published CPU weights/preprocessing were downloaded through the authenticated connector and replayed successfully in the new GPU environment; all 156 CPU artifacts plus 13 graphs, graph manifest and endpoint dataset match remote Git blobs. Raw unauthenticated artifact URLs returned 404; collaborators should use repository access and clone the branch. Verification records: outputs/published_cpu_data_verification.json and outputs/published_inference_artifact_check.json.


## Completed dynamic_node-focused experiment

The head-dropout GPU evaluation completed and independently verified all 39 runs, 200 epochs. It improves overall accuracy but fails the dynamic_node focus; see the summary above. Focus baselines for dynamic_node: CPU 6.285419887%, controlled GPU 5.551262236%. The dynamic_node-excluded internal diagnosis, frozen protocol, smoke, stochastic resume and CPU replay passed; no target held-out labels are used to train its three models. Models are initialized fresh; diagnostic/smoke weights are not reused.

Exact launch/resume command:

~~~powershell
Set-Location 'C:\Users\nikhi\Documents\Codex\2026-10-30\github-plugin-github-openai-curated-remote\work\sta-prediction-using-gnn-complete'
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' -u scripts/train_gnn_head_dropout_gpu.py --device cuda --threads 4 --epochs 200 --source-commit 486c547ca650356869fb120505e7626188374d35 --output results/gnn_head_dropout_gpu_v1
# After all 39 runs complete:
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/verify_head_dropout.py --results results/gnn_head_dropout_gpu_v1 --report results/gnn_head_dropout_gpu_comparison.json
~~~

No training is active. For any future launch, do not run a second copy while a job is active. The project lock/process scan prevents overlap. Keep all 39 runs and compare every circuit, including regressions, before preparing another candidate.


New overall-best inference uses scripts/infer_head_dropout.py with results/gnn_head_dropout_gpu_v1 model directories; previous LeakyReLU models use scripts/infer_leaky_gpu.py. Reproduce reports with scripts/verify_head_dropout.py followed by scripts/summarize_head_dropout_focus.py. Next: publish this completed evaluation, then target-excluded training-only diagnosis before one further change.


## Next prepared experiment: head LayerNorm

The head-dropout complete evaluation is published and remote-verified in 7b9c69d2dda5fc22f355449eb367d4745c260575. Next candidate is prepared and frozen, not launched: add per-endpoint LayerNorm after the head Linear, retaining dropout and all other settings. Target-excluded training-only activation diagnosis supports this test; no dynamic_node labels enter diagnosis or its training folds. New validation, stochastic resume, portable replay and matched CPU/GPU benchmark pass. GPU is 5.83499× faster for this model. Source/configuration: scripts/train_gnn_head_norm_gpu.py, configs/gnn_head_norm_gpu_v1.json, docs/GNN_HEAD_NORM_EXPERIMENT.md. Planned output results/gnn_head_norm_gpu_v1, all39 runs/200 epochs.


## Active head-LayerNorm experiment

Running from source4000f9b79dcfe511813350f0266df340647f7544 in results/gnn_head_norm_gpu_v1. One launcher/runtime pair12612/17716, advancing epochs and active GPU use are verified. No complete accuracy result yet. All39 runs and200 epochs remain required.

~~~powershell
Set-Location 'C:\Users\nikhi\Documents\Codex\2026-10-30\github-plugin-github-openai-curated-remote\work\sta-prediction-using-gnn-complete'
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' -u scripts/train_gnn_head_norm_gpu.py --device cuda --threads 4 --epochs 200 --source-commit 4000f9b79dcfe511813350f0266df340647f7544 --output results/gnn_head_norm_gpu_v1
# Only after all39 runs complete:
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/verify_head_norm.py --results results/gnn_head_norm_gpu_v1 --report results/gnn_head_norm_gpu_comparison.json
~~~


## Head-LayerNorm completed and rejected

All39 runs completed and independently verified. Source4000f9b79dcfe511813350f0266df340647f7544; results/gnn_head_norm_gpu_v1. dynamic_node3.3487892839% (SD0.1356987861), overall28.5990043686% (SD17.3940206786). Reject for accuracy; retain artifacts and report MAE/RMSE without substituting metrics. Best overall remains dropout59.2807071015%, target reference remains CPU6.2854198867%. No training is active. Publish this failure before another change. Reports: docs/GNN_HEAD_NORM_RESULTS.md and results/gnn_head_norm_dynamic_node.json.


## XGBoost analysis and next prepared mean-and-max experiment

LayerNorm failure publication c38305a9bb0a6811a96088970250b48f9ec2a038 is complete and all203 remote file hashes verified. XGBoost error/feature analysis is recorded in docs/XGBOOST_ERROR_FINDINGS_FOR_GNN.md and outputs/xgboost_gnn_error_analysis.json; no label/unit mismatch found, current output-delay correction already present. Next candidate, not launched: mean-and-max GraphSAGE on preserved head dropout, all39runs/200epochs, source/configuration scripts/train_gnn_meanmax_gpu.py and configs/gnn_meanmax_gpu_v1.json. It passed finite training/gradients, exact initial predictions, stochastic resume, CPU replay and an8.82628× matched GPU speedup. Estimated training21.16min before overhead. Focus remains dynamic_node versusCPU6.285420%, with every circuit/seed reported.


## Current update: physics-assisted GNN prepared

Main 4585f1e contains newer physics-assisted XGBoost v8 (93.817942%); the prior local structural-tree error analysis is historical, not current v8. User requested transfer into GNN. Fixed experiment and checks are documented in docs/GNN_PHYSICS_EXPERIMENT.md. Mean+max is deferred/unlaunched. Physics smoke and leakage tests passed; full 39 runs will start only after publishing source. No complete physics-GNN accuracy yet. All previous results retained; LayerNorm rejected; structural dropout remains strongest completed overall. Automation remains paused.
