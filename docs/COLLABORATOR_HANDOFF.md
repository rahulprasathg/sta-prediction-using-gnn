# Collaborator handoff

Updated 2026-11-11 (Asia/Kolkata). Automation remains paused.

## Current completed result

Physics-assisted standalone GraphSAGE is the strongest completed GNN: pooled within ±100 ps 95.511192387% (sample SD 1.126770242 points), macro 98.417321538%. dynamic_node 99.935600206% (SD 0.059023386). All 39 runs (13 whole-design holdouts × seeds 42/43/44 × 200 epochs) completed and independently verified. No training remains active.

Source commit: 6d929a2751ac8b446cadef6d7ffd05e51196cdec. The implementation transfers eight label-free physical pin timing features and physical-residual decomposition from main 4585f1e, with no tree predictions. Physical estimate alone is 65.488164178% overall / 70.170015456% dynamic_node, so neural correction contributes 30.023028210 pooled percentage points. Compared with structural dropout, pooled gain is 36.230485286 points. All thirteen circuits improve over structural dropout. JPEG remains weakest at 80.922099% (SD4.542357).

The physical input set is richer than the structural baselines; do not attribute the entire gain to architecture. Latest published XGBoost v8 is 93.817942% overall / 100% dynamic_node; its source and contextual metrics are preserved in provenance/pin_timing_main_4585. XGBoost v8 was not independently replayed in this run. Same reused benchmark circuits, no fresh-design guarantee; reserve unseen circuits for capstone confirmation.

## Reproduction

Use the pinned GPU environment requirements-gpu-hashed.txt (Windows Python 3.12.13, torch 2.9.1+cu126, PyG 2.8.1, RTX 3050 Laptop 4 GiB). Local environment: C:/Users/nikhi/Documents/Codex/gpu/sta/Scripts/python.exe. Original CPU environment is preserved. Full float32, AMP/TF32 off, four CPU threads, no workers. Matched CPU/GPU epoch time 0.62611352/0.11096356s (5.6425x). Training fit total 723.621959s, excluding preprocessing/replay; peak allocated 295044608 bytes.

- Verify manifest: python scripts/verify_published_inputs.py
- Boundary checks: python scripts/test_gnn_physics_data.py
- Replay all 39: python scripts/verify_physics.py --results results/gnn_physics_gpu_v1 --report results/gnn_physics_gpu_comparison.json
- Rebuild summaries: python scripts/summarize_physics.py
- Inference: python scripts/infer_physics.py --model-dir results/gnn_physics_gpu_v1/seed_42/dynamic_node --design dynamic_node --device cpu
- Exact original training/resume command: python scripts/train_gnn_physics_gpu.py --device cuda --source-commit 6d929a2751ac8b446cadef6d7ffd05e51196cdec --output results/gnn_physics_gpu_v1

Completed folds are hash-checked and skipped. Resume checkpoints retain optimizer/history/RNG/schedule locally, excluded from Git. All final models, preprocessing, predictions and histories are published. Feature cache is portable and hash-checked; no XGBoost package, machine-specific Liberty path or raw extraction is required to replay. Raw extractor provenance is included, but extraction was not rerun on Windows.

## Preserved controls and failures

- CPU LeakyReLU: overall 58.576315%, dynamic_node 6.285420%; publication e79555b346638b66f63ea6317997631fcdab954b.
- Unchanged GPU LeakyReLU: 57.753395% / 5.551262%; publication ab00f7cf8d02426f4f583ab5d6ccc37de51948c9.
- Structural head dropout: 59.280707% / 5.577022%; publication 7b9c69d2dda5fc22f355449eb367d4745c260575.
- Rejected head LayerNorm: 28.599004% / 3.348789%; publication c38305a9bb0a6811a96088970250b48f9ec2a038.
- Mean+max was prepared/smoke-tested locally but never full-launched; deferred when user requested latest XGBoost physics transfer. No accuracy claim for it.

The separate environment setup, Windows long-path installation failure/workaround and prior baseline interruption/resume remain documented in docs/GPU_SETUP.md and historical commits. No original CPU/model/data source was modified for this experiment.

## Results and publication

See docs/GNN_PHYSICS_RESULTS.md for every circuit and complete metrics; results/gnn_physics_summary.json for physics-only attribution; results/gnn_physics_gpu_comparison.json for independent verification, all seeds, paired changes and worst errors; results/gnn_physics_circuit_accuracy.csv for the report table. Portable example outputs/physics_inference_example.json. Manifests: outputs/gnn_physics_manifest.json and outputs/gpu_collaboration_manifest.json. Draft PR 1 on codex/gnn-standardized-cpu; no merge or main modifications.
