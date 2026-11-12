# Local GPU setup and validation

Status: GPU setup and validation passed. Controlled 39-run GPU baseline completed and passed independent verification. It regressed in accuracy; the CPU model remains strongest. See GNN_L1_LEAKY_GPU_RESULTS.md.

Detected on 2026-11-10: Windows 11 build 22000, NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB VRAM, driver 566.07, Python 3.12.13. Initial free VRAM 3867 MiB; initial free disk about 506 GiB. Project and all 13 validated graph files are local. Original CPU environment remains untouched.

Use a fresh Python 3.12.13 environment at the short user-scoped path C:\Users\nikhi\Documents\Codex\gpu\sta. Commands from the repository root (PowerShell):

~~~powershell
python -m venv 'C:\Users\nikhi\Documents\Codex\gpu\sta'
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' -m pip install --only-binary=:all: -r requirements-gpu-hashed.txt
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' -m pip check
& 'C:\Users\nikhi\Documents\Codex\gpu\sta\Scripts\python.exe' scripts/validate_gpu.py --output outputs/gpu_validation.json
~~~

Python must resolve to 3.12.13 before creating the environment. The observed CPU versions are recorded in requirements-cpu-observed.txt. The historical requirements-gnn-lock.txt contains Linux/CUDA packages and differs from this actual Windows CPU environment; do not use it for this GPU setup. requirements-gpu-lock.txt records all 42 installed packages, while requirements-gpu-hashed.txt pins their audited Windows/Python 3.12 wheel hashes. Offline clean-install resolution with hash checking passed; pip check reports no broken requirements. The wheel manifest provides filenames, sizes, hashes and download commands.

Compatibility sources checked on 2026-11-10:
- https://pytorch.org/get-started/previous-versions/ provides torch 2.9.1 Windows CUDA 12.6 wheels.
- https://docs.nvidia.com/cuda/archive/12.6.0/cuda-toolkit-release-notes/index.html lists Windows driver 560.76 for CUDA 12.6 GA, below the installed 566.07.
- https://pytorch-geometric.readthedocs.io/en/stable/install/installation.html documents minimal PyG installation without optional compiled extensions. This GraphSAGE uses the ordinary torch scatter backend.

No system CUDA toolkit, driver change, reboot, or paid resources are planned. Full precision float32, AMP off, TF32 off, cudnn benchmark off. CUDA scatter reductions may be nondeterministic; CPU/GPU or resumed/uninterrupted training need not be bitwise identical. Training starts from the same CPU initialization, then transfers parameters to CUDA. Adam defaults are retained; its device-dependent foreach dispatch may differ.

Validation measures three warm-up and five timed full-graph epochs on the same 12 training designs (gcd held out), with synchronized CUDA timing and CPU thread counts 1/2/4. It records memory, CPU/GPU epoch time, speedup and a 39×200 training-time estimate; preprocessing and verification add overhead. Four CPU threads are retained in the controlled baseline to preserve training-only target reductions. No DataLoader workers are used.

The separate runner retains the unchanged architecture, preprocessing, splits, seeds, loss and 200-epoch schedule. It moves inputs, edge indices, register masks, endpoint indices, constraints and residual targets to the selected device. Its checkpoints store CPU-portable weights, optimizer, epoch, history, elapsed training time, and Python/NumPy/CPU/CUDA RNG state. Learning rate is computed from the absolute epoch; there is no validation-label checkpoint selection. Recovery files are local only.

The project lock and inspected Python command lines reject overlapping jobs. Launcher/runtime processes in one ancestor chain count as one job. The lock is released on process exit; never remove it to bypass an active job. Resume uses the identical command, environment, source hashes and output path. Completed folds are checksum-verified before skipping.

Replay requires saved-device and CPU agreement at rtol=1e-5, atol=1e-5 ns, allowing normal float32 backend and CUDA scatter reduction differences. Maximum observed errors are recorded. This tolerance applies only to numerical replay; scoring remains absolute error ≤0.1 ns.

For a local run, keep the laptop plugged in, the lid open and the session awake. Check Windows Power & battery settings manually if needed. No power setting is changed by these scripts. If interrupted, completed artifacts are preserved and training resumes from the latest 20-epoch recovery checkpoint.

PowerShell in the agent shell fails with CET on this machine. Command Prompt successfully executes project-local Python. Process enumeration through tasklist/WMI was denied, but psutil successfully reports Python command lines.


Installation update: the original long project-local .venv-gpu path failed while extracting setuptools with Windows long paths disabled. That partial GPU environment is retained, unused. The separate GPU environment now uses the shorter user-scoped path C:\Users\nikhi\Documents\Codex\gpu\sta. No registry, driver or power-setting changes were made. Companion wheels downloaded successfully.


## Verified measurements

Full-graph training workload: the 12 designs excluding gcd, identical seed-42 CPU initialization, target normalization and Adam/L1 schedule; 3 warm-up + 5 timed epochs per setting. CPU seconds/epoch: threads 1 = 1.04025934; 2 = 0.70526016; 4 = 0.60747706. CUDA seconds/epoch: threads 1 = 0.10724028; 4 = 0.10561068. Matched four-thread speedup: 5.7520×. Selected four threads; full-graph workflow has zero DataLoader workers. These are runtime measurements, not accuracy results.

CUDA four-thread peak allocated memory: 296,036,352 bytes (282.322 MiB); peak reserved: 404,750,336 bytes (386 MiB). Process RSS at the sample: about 1.94 GiB. System RAM is 16,387,997,696 bytes with 8 physical / 16 logical CPU cores. Training-only 39×200 estimate: 823.763304 seconds, about 13.73 minutes; preprocessing, serialization, independent replay and thermal changes add time.

Finite losses and every parameter gradient passed. Serialized resume across epochs 100→101 passed; maximum parameter difference 7.450580596923828e-9, resumed LR 0.0009997779521645793. CPU artifact replay in the new GPU environment had zero CPU error and maximum CUDA error 2.384185791015625e-7 ns. The independent CPU inference CLI example also passed in this new environment. Full results and environment: outputs/gpu_validation.json.
