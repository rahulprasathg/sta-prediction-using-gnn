from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys
import numpy as np
import pandas as pd
import run_external as runner

R = Path("/home/rahul/fyp")
O = R / "results/external_validation_v1"
OUT = O / "joint_scoring_v1"
assert not OUT.exists(), "Scoring output already exists; inspect before rerunning."
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify(hashes):
    for path, expected in hashes.items():
        assert sha(path) == expected, "Changed artifact: " + path

seal_path = O / "joint_prediction_seal_v1.json"
assert sha(seal_path) == "3fbe5429ade3d09aeb3a22b4477dfbb26067c0de5c58c4c68c93671cab81ee7d"
seal = json.loads(seal_path.read_text())
verify(seal["hashes"])
runner.w.method_check()
verify(json.loads((O / "preserved_hashes.json").read_text()))

method_path = O / "joint_reference_method_lock_v1.json"
assert sha(method_path) == "9d6cbfebd06ab26e83b9c478455b0983ec5fa8d3772ef9ec8198c0ec2ed32b6b"
verify(json.loads(method_path.read_text())["hashes"])

def divide(a, b):
    return float(a / b) if b else None

def metrics(table):
    actual = table["slack_ns"].to_numpy()
    predicted = table["predicted_slack_ns"].to_numpy()
    error = predicted - actual
    absolute = np.abs(error)
    positive = actual < 0
    detected = predicted < 0
    tp = int(np.sum(positive & detected))
    fn = int(np.sum(positive & ~detected))
    fp = int(np.sum(~positive & detected))
    tn = int(np.sum(~positive & ~detected))
    worst_error = float(predicted.min() - actual.min())
    result = {
        "endpoints": len(table),
        "mae_ns": float(absolute.mean()),
        "rmse_ns": float(np.sqrt(np.mean(error**2))),
        "median_absolute_error_ns": float(np.median(absolute)),
        "p95_absolute_error_ns": float(np.percentile(absolute, 95)),
        "max_absolute_error_ns": float(absolute.max()),
        "mean_signed_error_ns": float(error.mean()),
        "actual_worst_slack_ns": float(actual.min()),
        "predicted_worst_slack_ns": float(predicted.min()),
        "signed_worst_slack_error_ns": worst_error,
        "absolute_worst_slack_error_ns": abs(worst_error),
        "actual_violation_endpoints": tp + fn,
        "predicted_violation_endpoints": tp + fp,
        "tp": tp, "fn": fn, "fp": fp, "tn": tn,
        "precision": divide(tp, tp + fp),
        "recall": divide(tp, tp + fn),
        "f1": divide(2*tp, 2*tp + fp + fn),
        "classification_accuracy": divide(tp + tn, len(table)),
        "false_positive_rate": divide(fp, fp + tn),
    }
    for tolerance in (0.05, 0.1, 0.2):
        result[f"within_{tolerance}_ns_count"] = int(np.sum(absolute <= tolerance))
        result[f"within_{tolerance}_ns_pct"] = float(100*np.mean(absolute <= tolerance))
    return result

tables, coverage, reference_hashes = [], {}, {}
for name, count in seal["endpoint_counts"].items():
    old = name.startswith("fresh_")
    folder = R / "results" / (
        "independent_validation_v1" if old else "external_validation_v1"
    ) / name

    if old:
        path = folder / "scored_predictions.csv"
        reference = pd.read_csv(path, float_precision="round_trip")[["node", "slack_ns"]]
        reference_hashes[str(path)] = sha(path)
    else:
        ref_folder = folder / "reference_joint_v1"
        audit_path = ref_folder / "reference_audit.json"
        audit = json.loads(audit_path.read_text())
        assert audit["prediction_seal_sha256"] == sha(seal_path)
        assert audit["reference_method_lock_sha256"] == sha(method_path)
        verify(audit["hashes"])
        status = json.loads((ref_folder / "process_status.json").read_text())
        assert status["returncode"] == 0
        reference = pd.read_csv(ref_folder / "reference.csv", float_precision="round_trip")
        reference_hashes.update(audit["hashes"])
        reference_hashes[str(audit_path)] = sha(audit_path)

    assert len(reference) == count and reference.node.is_unique, name
    assert np.isfinite(reference.slack_ns).all(), name
    coverage[name] = {"expected": count, "reference": len(reference), "models": {}}
    inference = json.loads((folder / "prediction/inference_audit.json").read_text())
    coverage[name]["exclusions"] = {
        k: v for k, v in inference["coverage"].items() if k.startswith("excluded_")
    }

    for model, subfolder in (("xgboost", "prediction"), ("gnn_ensemble", "gnn_prediction")):
        predictions = pd.read_csv(folder/subfolder/"predictions.csv", float_precision="round_trip")
        assert len(predictions) == count and predictions.node.is_unique
        assert set(predictions.node) == set(reference.node), (name, model)
        table = predictions.merge(reference, on="node", validate="one_to_one")
        assert np.isfinite(table.predicted_slack_ns).all()
        table.insert(0, "design", name)
        table.insert(1, "model", model)
        table["error_ns"] = table.predicted_slack_ns - table.slack_ns
        table["actual_violation"] = table.slack_ns < 0
        table["predicted_violation"] = table.predicted_slack_ns < 0
        tables.append(table)
        coverage[name]["models"][model] = len(table)

all_rows = pd.concat(tables, ignore_index=True)
per_design = []
for (design, model), table in all_rows.groupby(["design", "model"], sort=True):
    per_design.append({"design": design, "model": model, **metrics(table)})
pooled = [
    {"design": "ALL_SIX", "model": model, **metrics(table)}
    for model, table in all_rows.groupby("model", sort=True)
]
per_frame = pd.DataFrame(per_design)
pooled_frame = pd.DataFrame(pooled)

# Report equal-circuit averages only for rates/errors, with valid circuit counts.
macro_keys = [
    "mae_ns", "rmse_ns", "median_absolute_error_ns",
    "p95_absolute_error_ns", "max_absolute_error_ns", "mean_signed_error_ns",
    "signed_worst_slack_error_ns", "absolute_worst_slack_error_ns",
    "within_0.05_ns_pct", "within_0.1_ns_pct", "within_0.2_ns_pct",
    "precision", "recall", "f1", "classification_accuracy", "false_positive_rate",
]
macro = []
for model in ("xgboost", "gnn_ensemble"):
    records = [r for r in per_design if r["model"] == model]
    for key in macro_keys:
        values = [r[key] for r in records if r[key] is not None]
        macro.append({
            "model": model, "metric": key,
            "equal_circuit_mean": float(np.mean(values)) if values else None,
            "valid_circuits": len(values), "total_circuits": 6,
        })

old_xgb = [
    r for r in per_design
    if r["model"] == "xgboost" and r["design"].startswith("fresh_")
]
assert sum(r["within_0.1_ns_count"] for r in old_xgb) == 610
verify(seal["hashes"])
verify(json.loads((O/"preserved_hashes.json").read_text()))

OUT.mkdir()
all_rows.to_csv(OUT/"endpoint_results.csv", index=False)
per_frame.to_csv(OUT/"metrics_per_circuit.csv", index=False)
pooled_frame.to_csv(OUT/"metrics_pooled.csv", index=False)
pd.DataFrame(macro).to_csv(OUT/"metrics_macro.csv", index=False)

confusions = []
for record in per_design + pooled:
    for actual, predicted, key in (
        ("violation", "violation", "tp"), ("violation", "safe", "fn"),
        ("safe", "violation", "fp"), ("safe", "safe", "tn"),
    ):
        confusions.append({
            "design": record["design"], "model": record["model"],
            "actual": actual, "predicted": predicted, "count": record[key],
        })
pd.DataFrame(confusions).to_csv(OUT/"confusion_matrices.csv", index=False)

summary = {
    "completed_utc": datetime.now(timezone.utc).isoformat(),
    "prediction_seal_sha256": sha(seal_path),
    "reference_method_lock_sha256": sha(method_path),
    "coverage": coverage,
    "per_circuit": per_design,
    "pooled": pooled,
    "macro": macro,
    "classification": "Positive means violation: slack < 0 ns; rates are fractions; tolerance accuracy is percent",
    "undefined_metrics": "null in JSON and blank in CSV when denominator is zero",
    "limitations": [
        "Divider/CORDIC GNN evaluation is retrospective; four external circuits were predicted before reference labels.",
        "GNN is a 39-checkpoint ensemble of 12-design fits; XGBoost is one frozen 13-design deployment fit.",
        "Same-library, same-flow validation on six circuits; no claim of universal accuracy or end-to-end STA speedup.",
        "Worst-slack error compares the two minima; they may occur at different endpoints.",
    ],
}
(OUT/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for model in ("xgboost", "gnn_ensemble"):
        records = [r for r in per_design + pooled if r["model"] == model]
        fig, axes = plt.subplots(2, 4, figsize=(16, 8))
        for ax, record in zip(axes.flat, records):
            matrix = np.array([[record["tp"], record["fn"]],
                               [record["fp"], record["tn"]]])
            ax.imshow(matrix, cmap="Blues", vmin=0, vmax=max(1, matrix.max()))
            for (i, j), value in np.ndenumerate(matrix):
                ax.text(j, i, str(value), ha="center", va="center",
                        color="white" if value > matrix.max()/2 else "black")
            ax.set_xticks([0,1], ["Violation", "Safe"])
            ax.set_yticks([0,1], ["Violation", "Safe"])
            ax.set_xlabel("Predicted")
            ax.set_ylabel("Actual")
            ax.set_title(record["design"])
        for ax in list(axes.flat)[len(records):]:
            ax.axis("off")
        fig.suptitle(model + " — timing violation confusion matrices (slack < 0 ns)")
        fig.tight_layout(rect=(0,0,1,0.95))
        fig.savefig(OUT/f"confusion_matrices_{model}.png", dpi=180)
        plt.close(fig)
except ImportError:
    print("Matplotlib unavailable; confusion counts are saved in CSV.")

artifacts = {str(p): sha(p) for p in OUT.iterdir() if p.is_file()}
(OUT/"scoring_audit.json").write_text(json.dumps({
    "script_sha256": sha(Path(__file__)),
    "reference_hashes": reference_hashes,
    "output_hashes": artifacts,
    "protected_results_unchanged": True,
    "training_or_tuning_performed": False,
}, indent=2)+"\n")

columns = [
    "design", "model", "endpoints", "mae_ns", "rmse_ns",
    "within_0.1_ns_pct", "tp", "fn", "fp", "tn", "recall", "precision"
]
print("\n=== PER-CIRCUIT RESULTS ===")
print(per_frame[columns].to_string(index=False, float_format=lambda x:f"{x:.6f}"))
print("\n=== POOLED RESULTS ===")
print(pooled_frame[columns].to_string(index=False, float_format=lambda x:f"{x:.6f}"))
print("\nREPORTS SAVED:", OUT)
