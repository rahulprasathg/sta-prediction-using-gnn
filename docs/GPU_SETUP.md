# Local GPU setup and validation

Status: prepared; CUDA wheel installation in progress. GPU execution and acceleration are not yet validated.

Detected on 2026-11-10: Windows 11 build 22000, NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB VRAM, driver 566.07, Python 3.12.13. Initial free VRAM 3867 MiB; initial free disk about 506 GiB. Project and all 13 validated graph files are local. Original CPU environment remains untouched.

Use a fresh Python 3.12.13 environment named .venv-gpu. Commands from the repository root (PowerShell):

~~~powershell
python -m venv .venv-gpu
.\.venv-gpu\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu126
.\.venv-gpu\Scripts\python.exe -m pip install -r requirements-gpu-companion-lock.txt
.\.venv-gpu\Scripts\python.exe -m pip check
.\.venv-gpu\Scripts\python.exe scripts/validate_gpu.py --output outputs/gpu_validation.json
~~~

Python must resolve to 3.12.13 before creating the environment. The observed CPU versions are recorded in requirements-cpu-observed.txt. The historical requirements-gnn-lock.txt contains Linux/CUDA packages and differs from this actual Windows CPU environment; do not use it for this GPU setup. A final full GPU lock will be exported after installation and verification.

Compatibility sources checked on 2026-11-10:
- https://pytorch.org/get-started/previous-versions/ provides torch 2.9.1 Windows CUDA 12.6 wheels.
- https://docs.nvidia.com/cuda/archive/12.6.0/cuda-toolkit-release-notes/index.html lists Windows driver 560.76 for CUDA 12.6 GA, below the installed 566.07.
- https://pytorch-geometric.readthedocs.io/en/stable/install/installation.html documents minimal PyG installation without optional compiled extensions. This GraphSAGE uses the ordinary torch scatter backend.

No system CUDA toolkit, driver change, reboot, or paid resources are planned. Full precision float32, AMP off, TF32 off, cudnn benchmark off. CUDA scatter reductions may be nondeterministic; CPU/GPU or resumed/uninterrupted training need not be bitwise identical. Training starts from the same CPU initialization, then transfers parameters to CUDA. Adam defaults are retained; its device-dependent foreach dispatch may differ.

Validation measures three warm-up and five timed full-graph epochs on the same 12 training designs (gcd held out), with synchronized CUDA timing and CPU thread counts 1/2/4. It records memory, CPU/GPU epoch time, speedup and a 39×200 training-time estimate; preprocessing and verification add overhead. Four CPU threads are retained in the controlled baseline to preserve training-only target reductions. No DataLoader workers are used.

The separate runner retains the unchanged architecture, preprocessing, splits, seeds, loss and 200-epoch schedule. It moves inputs, edge indices, register masks, endpoint indices, constraints and residual targets to the selected device. Its checkpoints store CPU-portable weights, optimizer, epoch, history, elapsed training time, and Python/NumPy/CPU/CUDA RNG state. Learning rate is computed from the absolute epoch; there is no validation-label checkpoint selection. Recovery files are local only.

The project lock and inspected Python command lines reject overlapping jobs. Launcher/runtime processes in one ancestor chain count as one job. The lock is released on process exit; never remove it to bypass an active job. Resume uses the identical command, environment, source hashes and output path. Completed folds are checksum-verified before skipping.

Replay requires exact saved-device predictions and CPU agreement at rtol=1e-5, atol=1e-5 ns, allowing normal float32 backend differences. This tolerance applies only to numerical replay; scoring remains absolute error ≤0.1 ns.

For a local run, keep the laptop plugged in, the lid open and the session awake. Check Windows Power & battery settings manually if needed. No power setting is changed by these scripts. If interrupted, completed artifacts are preserved and training resumes from the latest 20-epoch recovery checkpoint.

PowerShell in the agent shell fails with CET on this machine. Command Prompt successfully executes project-local Python. Process enumeration through tasklist/WMI was denied, but psutil successfully reports Python command lines.
