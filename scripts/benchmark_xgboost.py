import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "xgboost_v3"
WARMUPS = 5
REPEATS = 30


def main():
    data = pd.read_csv(ROOT / "data" / "ml" / "endpoints_v3.csv")
    comparison = pd.read_csv(RESULTS / "comparison_v2_v3.csv")
    rows = []

    for design in comparison["design"]:
        folder = RESULTS / design
        report = json.loads((folder / "metrics.json").read_text())
        preprocessing = joblib.load(folder / "preprocessing.joblib")
        booster = xgb.Booster()
        booster.load_model(folder / "model.ubj")
        booster.set_param({"device": "cuda:0", "nthread": 4})

        test = data[data["design"] == design].copy()
        features = test[report["features"]]

        def predict_batch():
            encoded = preprocessing.transform(features).astype(np.float32)

            # Fresh DMatrix each time avoids timing cached predictions.
            matrix = xgb.DMatrix(encoded, nthread=4)
            return booster.predict(matrix)

        for _ in range(WARMUPS):
            predicted = predict_batch()

        device = json.loads(booster.save_config())[
            "learner"
        ]["generic_param"]["device"]
        if not device.startswith("cuda"):
            raise RuntimeError(f"{design}: GPU is not active")

        saved = pd.read_csv(folder / "predictions.csv")
        if saved["node"].duplicated().any():
            raise ValueError(f"{design}: duplicate saved predictions")
        if set(saved["node"]) != set(test["node"]):
            raise ValueError(f"{design}: prediction coverage mismatch")

        expected = saved.set_index("node").loc[
            test["node"], "predicted_slack_ns"
        ].to_numpy()
        np.testing.assert_allclose(
            predicted, expected, rtol=1e-5, atol=1e-5
        )

        elapsed_ms = []
        for _ in range(REPEATS):
            start = perf_counter()
            predicted = predict_batch()
            # predict returns a host NumPy array containing the results.
            elapsed_ms.append((perf_counter() - start) * 1000)

        row = {
            "design": design,
            "endpoints": len(test),
            "device": device,
            "warmups": WARMUPS,
            "repeats": REPEATS,
            "median_batch_ms": float(np.median(elapsed_ms)),
            "p10_batch_ms": float(np.percentile(elapsed_ms, 10)),
            "p90_batch_ms": float(np.percentile(elapsed_ms, 90)),
            "scope": "encoding + fresh DMatrix + prediction to host",
        }
        rows.append(row)
        print(
            f"{design}: {len(test)} endpoints; "
            f"median={row['median_batch_ms']:.3f} ms; "
            f"p10–p90={row['p10_batch_ms']:.3f}–"
            f"{row['p90_batch_ms']:.3f} ms"
        )

    output = RESULTS / "inference_benchmark.csv"
    pd.DataFrame(rows).to_csv(output, index=False)
    print("Saved:", output)


if __name__ == "__main__":
    main()