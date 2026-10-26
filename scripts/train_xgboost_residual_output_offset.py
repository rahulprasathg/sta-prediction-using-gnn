import argparse
import json
import math
import hashlib
from time import perf_counter
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.compose import ColumnTransformer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import OneHotEncoder
from extract_structural_features import NEIGHBOUR_FEATURES
from extract_structural_features_v3 import CONE_FEATURES

ROOT = Path(__file__).resolve().parents[1]

CATEGORICAL = ["cell_type", "node_kind"]
NUMERIC = [
    "data_input_pin_count",
    "data_predecessor_count",
    "data_successor_count",
    "logic_depth",
    "clock_period_ns",
    "configured_input_delay_ns",
    "endpoint_output_delay_ns",
]
NUMERIC = NUMERIC + NEIGHBOUR_FEATURES + CONE_FEATURES
FEATURES = CATEGORICAL + NUMERIC


def metrics(actual, predicted):
    return {
        "mae_ns": float(mean_absolute_error(actual, predicted)),
        "rmse_ns": float(math.sqrt(mean_squared_error(actual, predicted))),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-design", required=True)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/repaired_v1/endpoints.csv")
    parser.add_argument("--results", type=Path, default=ROOT / "results/xgboost_residual_output_offset_v1")
    args = parser.parse_args()

    data = pd.read_csv(args.dataset)
    global NUMERIC, FEATURES
    optional = {"upstream_2hop_BUF_count", "upstream_2hop_CLKBUF_count"}
    NUMERIC = [key for key in NUMERIC if key in data.columns or key not in optional]
    FEATURES = CATEGORICAL + NUMERIC
    required = ["design", "node", "slack_ns"] + FEATURES
    if data[required].isna().any().any():
        raise ValueError("Missing values in dataset")
    if data.duplicated(["design", "node"]).any():
        raise ValueError("Duplicate endpoint rows")
    if not np.isfinite(data[NUMERIC + ["slack_ns"]].to_numpy()).all():
        raise ValueError("Non-finite features or targets")

    designs = sorted(data["design"].unique())
    if args.test_design not in designs:
        raise ValueError(f"Unknown design: {args.test_design}")

    train = data[data["design"] != args.test_design].copy()
    test = data[data["design"] == args.test_design].copy()
    if train.empty or test.empty:
        raise ValueError("Empty training or test split")

    # Fit category encoding exclusively on training designs.
    preprocessing = ColumnTransformer([
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            CATEGORICAL,
        ),
        ("numeric", "passthrough", NUMERIC),
    ])

    X_train = preprocessing.fit_transform(train[FEATURES]).astype(np.float32)
    X_test = preprocessing.transform(test[FEATURES]).astype(np.float32)
    y_train = (train["clock_period_ns"] - train["endpoint_output_delay_ns"] - train["slack_ns"]).to_numpy(dtype=np.float32)
    y_test = test["slack_ns"].to_numpy(dtype=np.float64)

    parameters = {
        "objective": "reg:squarederror",
        "tree_method": "hist",
        "device": "cuda:0",
        "n_estimators": 300,
        "max_depth": 4,
        "learning_rate": 0.05,
        "subsample": 1.0,
        "colsample_bytree": 1.0,
        "random_state": 42,
        "n_jobs": 4,
    }
    model = xgb.XGBRegressor(**parameters)
    fit_start = perf_counter()
    model.fit(X_train, y_train)
    fit_seconds = perf_counter() - fit_start

    booster = model.get_booster()
    configuration = json.loads(booster.save_config())
    device = configuration["learner"]["generic_param"]["device"]
    if not device.startswith("cuda"):
        raise RuntimeError(f"Expected GPU training, got {device}")

    # DMatrix prediction avoids the CPU-array inplace-prediction mismatch.
    predicted_residual = booster.predict(xgb.DMatrix(X_test))
    predicted = (test["clock_period_ns"] - test["endpoint_output_delay_ns"]).to_numpy(dtype=np.float64) - predicted_residual
    if not np.isfinite(predicted).all():
        raise ValueError("Non-finite predictions")

    training_mean = float(train["slack_ns"].mean())
    training_median = float(train["slack_ns"].median())
    mean_predictions = np.full(len(test), training_mean)

    report = {
        "test_design": args.test_design,
        "target": "clock_period_ns - endpoint_output_delay_ns - slack_ns",
        "prediction_reconstruction": "slack_ns = clock_period_ns - endpoint_output_delay_ns - model_output",
        "dataset": str(args.dataset.resolve()),
        "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        "fit_seconds": fit_seconds,
        "train_designs": sorted(train["design"].unique()),
        "train_endpoints": len(train),
        "test_endpoints": len(test),
        "features": FEATURES,
        "parameters": parameters,
        "training_device": device,
        "xgboost_version": xgb.__version__,
        "xgboost": metrics(y_test, predicted),
        "training_mean_baseline": metrics(y_test, mean_predictions),
        "training_mean_slack_ns": training_mean,
        "training_median_baseline": metrics(y_test, np.full(len(test), training_median)),
        "training_median_slack_ns": training_median,
        "weighting": "equal weight per endpoint",
    }

    output = args.results / args.test_design
    output.mkdir(parents=True, exist_ok=True)

    predictions = test[["design", "node", "slack_ns"]].copy()
    predictions["predicted_slack_ns"] = predicted
    predictions["absolute_error_ns"] = np.abs(y_test - predicted)
    predictions.to_csv(output / "predictions.csv", index=False)

    model.save_model(output / "model.ubj")
    joblib.dump(preprocessing, output / "preprocessing.joblib")
    (output / "metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )

    print(json.dumps(report, indent=2, allow_nan=False))
    print(f"Saved results: {output}")


if __name__ == "__main__":
    main()
