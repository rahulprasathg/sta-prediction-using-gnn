# Repaired-design validation checkpoint — 2026-10-24

## Accepted result

All 13 repaired candidates are accepted under the documented benchmark_v1 assumptions. `data/repaired_v1/manifest.json` is the authoritative graph manifest: 19,686 labeled endpoints, no withheld designs. Original datasets and exploratory XGBoost results remain unchanged. JPEG passed 216,300 formal proof points with exit status zero; ETHMAC passed 150,913. Endpoint identities, electrical reports and graph checks are recorded with source hashes.

## What this commit includes

- Repair, audit, formal/STA validation and graph-generation scripts.
- The benchmark interface profile, manifests and technology inputs with their original notices.
- Repaired graph JSONs, candidate netlists, parasitics, placement databases, timing/electrical reports and formal proof evidence.
- Earlier failed and interrupted attempts, preserved as historical evidence. A failed historical log does not override the accepted proof named by the manifest.
- Updated progress and daily logs, including assumptions and unfinished work.

Large result files over 5 MiB are stored as lossless `.gz` siblings. `results/repair_archive_manifest.json` records original paths, byte counts and SHA-256 values. Original local files are retained and ignored by Git. The graph JSONs remain directly readable. Git attributes preserve generated evidence bytes and disable whitespace lint only for result/technology files; source checks accept CRLF line endings.

From a fresh clone, restore result paths before running scripts that consume logs, netlists, SPEFs or databases:

```sh
python3 scripts/restore_repair_artifacts.py
```

Restoration checks hashes and refuses to overwrite differing local files. The recorded absolute paths describe the original `/home/rahul/fyp` run; a different checkout location requires adapting script paths. The installed Yosys/OpenROAD/OpenSTA tools and Nangate45 Liberty file at `/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib` remain external dependencies. This checkpoint is evidence-preserving, not a fully portable installer.

## Explicit exclusions

Python caches are excluded. `scripts/prepare_gcd_repair.py` is an earlier incorrectly named Tcl copy; the working `.tcl` script is included. No result history is discarded. The temporary 8 GiB swap file used for JPEG was disabled and removed after completion; its cleanup record is retained.

## Scope and next work

Formal proofs use corresponding-state relations, explicit clock/reset modeling where needed, and documented asynchronous reset-edge assumptions. Timing uses the typical corner, ideal clocks and placement-estimated RC. Reset/cross-clock exclusions and missing minimum I/O budgets remain documented. This is not routed multi-corner signoff.

Repaired feature tables and XGBoost retraining/evaluation are not complete. No repaired-dataset accuracy improvement is claimed. The next task is regenerating features from the accepted sources, then training on the local GPU with whole-design holdouts and training-only preprocessing.
