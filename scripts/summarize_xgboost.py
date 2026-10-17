import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "xgboost_v2"
DESIGNS = [
    "gcd", "uart", "spi", "dynamic_node", "aes", "jpeg",
    "ethmac", "fifo", "s298", "s344", "s386", "s400", "s510",
]

rows = []
for design in DESIGNS:
    report = json.loads((RESULTS / design / "metrics.json").read_text())
    if report["test_design"] != design:
        raise ValueError(f"{design}: incorrect test design")
    if set(report["train_designs"]) != set(DESIGNS) - {design}:
        raise ValueError(f"{design}: incorrect training split")

    rows.append({
        "design": design,
        "role": "development" if design == "gcd" else "exploratory_evaluation",
        "endpoints": report["test_endpoints"],
        "mae_ns": report["xgboost"]["mae_ns"],
        "rmse_ns": report["xgboost"]["rmse_ns"],
        "mean_baseline_mae_ns": report["training_mean_baseline"]["mae_ns"],
        "mean_baseline_rmse_ns": report["training_mean_baseline"]["rmse_ns"],
    })

summary = pd.DataFrame(rows)
summary.to_csv(RESULTS / "summary.csv", index=False)

evaluation = summary[summary["design"] != "gcd"]
count = int(evaluation["endpoints"].sum())
aggregate = {
    "scope": "12 exploratory held-out designs; excludes GCD development case",
    "designs": len(evaluation),
    "endpoints": count,
    "macro_mae_ns": float(evaluation["mae_ns"].mean()),
    "pooled_mae_ns": float(
        (evaluation["mae_ns"] * evaluation["endpoints"]).sum() / count
    ),
    "pooled_rmse_ns": math.sqrt(
        float(
            (evaluation["rmse_ns"] ** 2 * evaluation["endpoints"]).sum()
            / count
        )
    ),
    "mean_baseline_macro_mae_ns": float(
        evaluation["mean_baseline_mae_ns"].mean()
    ),
}

(RESULTS / "aggregate_metrics.json").write_text(
    json.dumps(aggregate, indent=2, allow_nan=False) + "\n"
)

print(summary.to_string(index=False, float_format="%.4f"))
print("\nAggregate metrics:")
print(json.dumps(aggregate, indent=2))
print(f"\nSaved summary and aggregate metrics in: {RESULTS}")