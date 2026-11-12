# Linux environment for fresh-circuit validation

The saved-result audit completed on 2026-11-11. All 39 physics-assisted GNN models replayed successfully, all 1047 manifest entries passed SHA256 verification, and label/holdout perturbation checks passed. The pooled accuracy remains 95.511192387% within 100 ps. These are repeated benchmark results.

This directory prepares the Linux EDA tools needed to generate new circuit inputs and OpenSTA reference values. The Docker image has not been built or executed in this Windows session. Docker is absent from PATH and WSL returns Access is denied. A functioning Linux container runtime is required to execute the commands below.

## Build and check

From the repository root in PowerShell with Docker Desktop running Linux containers:

```powershell
docker build --build-arg BUILD_THREADS=4 -t sta-validation-eda:20261111 validation/linux
docker run --rm --mount "type=bind,source=$PWD,target=/workspace" sta-validation-eda:20261111
docker image inspect sta-validation-eda:20261111 --format '{{.Id}}' > outputs/linux-validation-image-id.txt
docker save -o outputs/linux-validation-eda-image.tar sta-validation-eda:20261111
```

The preflight records tool versions, source/submodule commits, installed package versions and the Liberty hash. OpenROAD Flow Scripts and standalone OpenSTA use exact source commits in the Dockerfile. The Ubuntu tag and package repositories remain mutable. Archive the built image and its identity for replay of the actual validated environment. A source-pinned build recipe alone does not guarantee byte-identical rebuilds.

The image builds OpenROAD and Yosys through the official ORFS local build workflow and builds standalone OpenSTA with CMake. Four build threads limit compilation concurrency. Compilation and execution still need validation on a working Linux runtime.

Official build instructions are available at https://openroad-flow-scripts.readthedocs.io/en/latest/user/BuildLocally.html and https://github.com/The-OpenROAD-Project/OpenSTA.

## Frozen fresh-circuit evaluation protocol

1. Register at least three additional sequential circuits and source hashes before examining their prediction errors. Exclude the existing thirteen circuits and renamed copies. Record shared IP or family overlap.
2. Freeze the published architecture, features, training recipe, tolerance and existing dataset at result commit bdb087baeec076e59087940d5f926ee516fcab38. Any adaptation after seeing new labels constitutes a separate exploratory experiment.
3. Generate mapped Nangate45 netlists, SDC constraints, placed and repaired designs, placement-estimated SPEF and OpenSTA max-path slack. Record tool versions, corners, clock assumptions, units and input hashes. Check equivalence and electrical validity before scoring.
4. Extract structural and pin-timing inputs independently of reference slack. Record coverage and ensure unique design/endpoint identities. Do not reuse old cached physical features for new circuits.
5. Use the previously saved aes-holdout models for all three seeds as the fixed primary checkpoints. Their twelve training circuits and fitted preprocessing are already documented. This choice is made before obtaining new circuit labels. Evaluate every seed. The aes exclusion is a checkpoint selection decision, not an assertion that aes is a special validation circuit.
6. Run inference with frozen preprocessing, then join predictions to OpenSTA labels by endpoint identity. Report physics alone and the physics-assisted GNN on identical endpoints. Report all circuits, pooled and macro within-100-ps accuracy, MAE, RMSE, per-seed values, sample SD and largest errors. Report failed circuits and coverage explicitly.
7. Preserve the input manifest, frozen checkpoints, preprocessing, predictions, OpenSTA reports, scripts, environment identity and audit report in Git or a checksum-addressed artifact archive. Describe fresh-circuit accuracy separately from the existing 95.51% benchmark result.

Model training and replay can continue in the existing Windows GPU environment. This container supplies EDA tools. Fresh-circuit generation, extraction and scoring remain pending.
