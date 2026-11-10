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

Scoring status and measured results will be appended after the frozen prediction
milestone is published and OpenSTA reference evaluation completes.
