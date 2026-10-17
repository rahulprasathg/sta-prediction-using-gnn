from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "xgboost_v3"
OUTPUT = RESULTS / "plots"
OUTPUT.mkdir(parents=True, exist_ok=True)

comparison = pd.read_csv(RESULTS / "comparison_v2_v3.csv")
designs = comparison["design"].tolist()

# Each design receives its own bar, regardless of endpoint count.
fig, ax = plt.subplots(figsize=(12, 5))
positions = np.arange(len(designs))
width = 0.38
ax.bar(positions - width / 2, comparison["v2_mae_ns"], width, label="V2")
ax.bar(positions + width / 2, comparison["v3_mae_ns"], width, label="V3")
ax.set_xticks(positions, designs, rotation=45, ha="right")
ax.set_ylabel("MAE (ns)")
ax.set_title("Exploratory leave-one-design-out XGBoost results")
ax.legend()
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(OUTPUT / "mae_v2_vs_v3.png", dpi=180)
plt.close(fig)

# Separate scales expose each design's errors without hiding small designs.
fig, axes = plt.subplots(4, 4, figsize=(16, 15))
for ax, design in zip(axes.flat, designs):
    data = pd.read_csv(RESULTS / design / "predictions.csv")
    actual = data["slack_ns"].to_numpy()
    predicted = data["predicted_slack_ns"].to_numpy()
    if not np.isfinite(actual).all() or not np.isfinite(predicted).all():
        raise ValueError(f"{design}: non-finite values")

    lower = min(actual.min(), predicted.min())
    upper = max(actual.max(), predicted.max())
    padding = max((upper - lower) * 0.05, 0.01)
    limits = (lower - padding, upper + padding)

    ax.scatter(actual, predicted, s=8, alpha=0.35, rasterized=True)
    ax.plot(limits, limits, "--", color="black", linewidth=1)
    ax.axhline(0, color="grey", linewidth=0.6)
    ax.axvline(0, color="grey", linewidth=0.6)
    ax.set_xlim(limits)
    ax.set_ylim(limits)
    ax.set_aspect("equal", adjustable="box")
    suffix = " [development]" if design in {"gcd", "jpeg"} else ""
    ax.set_title(design + suffix, fontsize=10)
    ax.set_xlabel("Actual slack (ns)", fontsize=8)
    ax.set_ylabel("Predicted slack (ns)", fontsize=8)
    ax.tick_params(labelsize=8)

for ax in list(axes.flat)[len(designs):]:
    ax.set_visible(False)

fig.suptitle(
    "V3 exploratory predictions — separate scales per design",
    fontsize=15,
)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(OUTPUT / "actual_vs_predicted.png", dpi=180)
plt.close(fig)

print("Saved:", OUTPUT / "mae_v2_vs_v3.png")
print("Saved:", OUTPUT / "actual_vs_predicted.png")