# Locked first new-circuit evaluation

This work uses one deployment model fitted once on the 13 existing development
designs and evaluates two newly authored circuits. It preserves the protected
v8 development benchmark (18,469/19,686 within 0.1 ns) and every holdout model.
It does not use the rejected local GNN experiment.

## Circuit selection and scope

- `fresh_divider16`: iterative unsigned 16-bit restoring divider, with a defined
  divide-by-zero result and a completion pulse.
- `fresh_cordic8`: eight-stage signed 16-bit CORDIC rotation pipeline. It uses
  Q2.14 angle constants, finite-width wraparound, and no gain normalization.

Both RTL sources were authored for this evaluation, rather than taken from the
training circuits or renamed benchmark variants. The initially considered
ISCAS s820/s1423 pair was excluded after the user reported prior use or timing
inspection of at least one. This small authored-circuit sample tests the
deployment pipeline on unseen circuits; it is not a representative external
benchmark or proof of generalization across design families/libraries.

## Fixed method and protocol

The single model retains the fixed physics-assisted recipe: 300 trees, depth 4,
learning rate 0.05, squared error, seed 42, histogram training on the local RTX
4050, equal endpoint weighting, and no early stopping or parameter search.
All 19,686 development endpoints enter this deployment fit. A separate
preprocessing function fits all 13 designs without changing the existing
holdout guard in `scripts/gnn_data.py`.

Inference constructs a graph directly from the new mapped netlist and reads
Liberty, SPEF, SDC and the explicit electrical profile. It does not read a
labeled graph or timing reference. It supports one ideal rising-edge clock,
uniform I/O delays and the existing Nangate45 benchmark profile. Unsupported
SDC commands, clock topologies, cells, SPEF structures and unreachable endpoints
raise errors. This is a bounded deployment interface, not arbitrary SDC support.

Both circuits use a fixed 2 ns clock and 0.4 ns input/output delays. Placement
uses 30% utilization, 0.40 density, Nangate45 typical Liberty and placement RC.
Input buffering and `repair_design` match the existing electrical repair flow.
OpenROAD internally analyzes electrical timing/slew during repair; its logs
are excluded from fitting and prediction features. No setup repair, constraint
relaxation or new-circuit timing report is used to select the model.

The method/source/model/RTL/constraint hashes are recorded in
`results/independent_validation_v1/method_lock.json`. Predictions for BOTH
circuits must be written and hashed in `prediction_seal.json` before invoking
standalone OpenSTA for scoring. `labels_opened.json` permanently closes the
pre-label preparation stages. No post-score tuning is permitted while retaining
the independent-evaluation claim for these circuits.

Eligible endpoints are reachable register D pins and nonconstant output ports,
using maximum-delay paths. Asynchronous set/reset and minimum-delay checks are
excluded. Expected endpoint identities are enumerated before scoring; duplicate,
missing or unexpected reference endpoints fail the coverage check.

Primary metric: `abs(predicted_slack_ns - OpenSTA_slack_ns) <= 0.1`.
Report per-design and pooled counts, percentages, MAE, RMSE and worst errors.
Violation metrics are evaluated only when actual negative slack exists. No
end-to-end STA speedup is claimed.

## Verification before labels

- Existing GCD netlist: all graph/structural/constraint fields match the accepted
  development graph exactly; all eight physical features match the cache with
  maximum difference 0.0 ns across 53 endpoints.
- Unsupported SDC constructs are rejected, and the 13-design invocation of the
  historical holdout preprocessor still fails as intended.
- Divider RTL passes 256 directed/random transactions, including zero divisor.
- CORDIC RTL passes 256 streaming vectors against a separate Python integer
  reference, including signed shifts, wraparound and validity latency.
- The one deployment GPU model passes saved-checkpoint replay.
- Each electrically repaired netlist passes Yosys equivalence against its
  corresponding mapped pre-repair netlist.

## Commands and artifacts

Run from the repository with `venv/bin/python`. Existing output directories are
intentionally refused; these commands are a recorded workflow, not permission to
overwrite or refit the published evaluation.

```bash
venv/bin/python scripts/independent_validation/test_deployment.py
venv/bin/python scripts/independent_validation/prepare_sources.py
venv/bin/python scripts/independent_validation/functional_checks.py
venv/bin/python scripts/independent_validation/deployment.py train --output results/independent_validation_v1/deployment
venv/bin/python scripts/independent_validation/workflow.py freeze
venv/bin/python scripts/independent_validation/workflow.py prepare
venv/bin/python scripts/independent_validation/workflow.py predict
venv/bin/python scripts/independent_validation/workflow.py score
```

The functional checks use a locally extracted Ubuntu `iverilog` 12.0 package;
the tool installation is not committed. Runtime inputs retain their original
absolute WSL paths in the audit records. The preservation manifest is local
only because it also hashes intentional uncommitted GNN work; the experiment
files themselves are never published by this workstream.

## Measured outcome — 10 November 2026

| Circuit | Correct / eligible | Within 0.1 ns | MAE (ns) | RMSE (ns) | Worst absolute error (ns) |
|---|---:|---:|---:|---:|---:|
| fresh_divider16 | 121 / 121 | 100.00% | 0.044260307 | 0.054724790 | 0.088472772 |
| fresh_cordic8 | 489 / 489 | 100.00% | 0.017270252 | 0.022274371 | 0.065074686 |
| Pooled | 610 / 610 | 100.00% | 0.022624017 | 0.031492578 | 0.088472772 |

This means every prediction is within the tolerance, not exact equality.
There were zero missing predictions, duplicate reference endpoints or eligible
endpoints without a reference result. No constant outputs needed exclusion.
Both designs had zero reported max-capacitance/max-slew violations.

All reference slack was positive: divider 0.9155–1.442 ns, CORDIC 0.6899–1.446 ns.
Violation detection/recall therefore remains unevaluated. The result meets a
90% tolerance target on this particular sample only; it does not establish that
target across arbitrary unseen circuits. Neither circuit may subsequently be
tuned against and reused as untouched confirmation.

The frozen-prediction milestone was committed and pushed as `8105db0` before
OpenSTA scoring. The prediction seal SHA-256 is
`61dbc29643ec007c5102db654fad2f0e808e02c7bf6cce8ac697ecee8e2db1c5`.
The scorer recorded label exposure before running OpenSTA, verified all frozen
hashes afterward, and confirmed the existing protected results and local GNN
files were unchanged. The shared progress/daily-log files retain their original
uncommitted GNN edits and were not included in these commits.

An independent standard-library calculation from raw OpenSTA JSON reproduces
610/610 and the reported error metrics. A second netlist parser (Yosys) exactly
matches all data edges and endpoint identities: divider 596 cells / 1,279 data
edges; CORDIC 3,134 cells / 6,620 data edges. These checks do not refit or change
the predictions.

Result files under `results/independent_validation_v1/`:

- `summary.json`, `scored_predictions.csv`, `worst_errors.csv`.
- `independent_audit.json`, `prediction_seal.json`, `labels_opened.json`.
- Each circuit's `coverage.json`, `reference_checks.json`, `electrical.rpt`,
  frozen predictions/features and physical inputs.

Recheck the new results without training:

```bash
venv/bin/python scripts/independent_validation/verify_results.py
```

The next broader validation should use an independently sourced, confirmed
untouched external design with prespecified constraints, preferably including
actual timing violations. It must retain this frozen model or explicitly mark
any later model revision as a new experiment requiring fresh test circuits.
