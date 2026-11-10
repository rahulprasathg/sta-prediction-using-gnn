# Collaborator handoff

Updated 2026-11-10. Existing automation remains paused.

## Best completed model

LeakyReLU L1 standalone GraphSAGE, results/gnn_l1_leaky_v1. All 39 CPU runs independently reverified locally on 2026-11-10, including 156 artifact hashes, original source hashes, refitted training-only preprocessing, endpoint/label alignment, histories and model replay. All seven original sources match published commit e79555b346638b66f63ea6317997631fcdab954b byte-for-byte. Full verification: outputs/cpu_leaky_verified_20261110.json.

Mean pooled within ±0.1 ns: 58.5763148092%, sample SD 1.7978328052 percentage points. Macro within100ps: 51.3303923554%. Pooled MAE 0.1774635007 ns; pooled RMSE 0.2950410084 ns. Compared with preceding L1: +0.4724169461 points / +0.8130555151% relative. gcd, jpeg and spi regressed; preserve both completed models. No statistical significance or unseen-design generalization is established.

## Current GPU work

Completed and verified: separate CUDA runner, project lock, process/result/RAM/VRAM preflight, optimizer and Python/NumPy/CPU/CUDA RNG resume, full-graph CPU/GPU benchmark, portable inference and independent complete-evaluation verifier. Separate GPU environment: C:\Users\nikhi\Documents\Codex\gpu\sta; torch 2.9.1+cu126, PyG 2.8.1, Python 3.12.13. All 42 packages are pinned with wheel hashes; clean-install resolution/hash verification and pip check pass. CPU environment and completed CPU artifacts remain intact.

Measured four-thread epoch time: CPU 0.60747706 s, GPU 0.10561068 s (5.7520×). GPU peak allocated 282.322 MiB, reserved 386 MiB. Training-only 39×200 estimate is 13.73 minutes; allow preprocessing, serialization and verification overhead. Finite losses/gradients, portable inference and serialized resume across epoch 100→101 passed. Maximum resumed parameter difference 7.45e-9; CPU artifact CUDA inference replay error ≤2.3842e-7 ns. See outputs/gpu_validation.json and docs/GPU_SETUP.md.

Running: controlled GPU baseline (13 holdouts × seeds 42/43/44 × 200 epochs), output results/gnn_l1_leaky_gpu_v1. Source commit d0b7cf33a0c7f8802c4fbe9c2da9376066e08803. Launch verified through one launcher/runtime pair (PIDs 2928/4228), advancing epoch output and nvidia-smi GPU utilization. No neural candidate is prepared or running. No GPU accuracy improvement is claimed. Complete, independently verify and publish the baseline before preparing a candidate. Reserve genuinely unseen designs for final confirmation.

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
