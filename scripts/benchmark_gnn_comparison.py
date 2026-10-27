"""Compare inference from in-memory raw features to host slack predictions."""
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import torch
import torch_geometric
import xgboost as xgb

from gnn_data import EXPECTED_SHA, load_graphs
from gnn_model import EndpointGraphSAGE
from train_gnn import sha

ROOT = Path(__file__).resolve().parents[1]
WARMUPS = 5
REPEATS = 30


def expected_predictions(folder, design, names):
    saved = pd.read_csv(
        folder / "predictions.csv", float_precision="round_trip"
    )
    assert not saved.duplicated(["design", "node"]).any()
    assert set(saved["design"]) == {design}
    assert set(saved["node"]) == set(names)
    return saved.set_index("node").loc[
        names, "predicted_slack_ns"
    ].to_numpy()


def measure(predict, expected, design, model_name, seed, endpoints):
    for _ in range(WARMUPS):
        predicted, _ = predict()
    np.testing.assert_allclose(predicted, expected, rtol=1e-5, atol=1e-5)

    samples = []
    for repeat in range(REPEATS):
        torch.cuda.synchronize()
        start = perf_counter()
        predicted, preparation_ms = predict()
        torch.cuda.synchronize()
        total_ms = (perf_counter() - start) * 1000
        # Validation is deliberately outside the measured interval.
        np.testing.assert_allclose(predicted, expected, rtol=1e-5, atol=1e-5)
        samples.append({
            "design": design,
            "model": model_name,
            "seed": seed,
            "repeat": repeat,
            "total_ms": total_ms,
            "preparation_ms": preparation_ms,
            "prediction_stage_ms": total_ms - preparation_ms,
        })

    totals = [s["total_ms"] for s in samples]
    row = {
        "design": design,
        "model": model_name,
        "seed": seed,
        "endpoints": endpoints,
        "warmups": WARMUPS,
        "repeats": REPEATS,
        "median_batch_ms": float(np.median(totals)),
        "p10_batch_ms": float(np.percentile(totals, 10)),
        "p90_batch_ms": float(np.percentile(totals, 90)),
        "median_preparation_ms": float(np.median([
            s["preparation_ms"] for s in samples
        ])),
        "median_prediction_stage_ms": float(np.median([
            s["prediction_stage_ms"] for s in samples
        ])),
    }
    print(
        f"{design:12s} {model_name:17s} seed={str(seed):4s} "
        f"median={row['median_batch_ms']:.3f} ms",
        flush=True,
    )
    return row, samples


def main():
    assert torch.cuda.is_available(), "CUDA unavailable"
    torch.set_num_threads(4)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False

    graphs = load_graphs()
    dataset = ROOT / "data/repaired_v1/endpoints.csv"
    assert sha(dataset) == EXPECTED_SHA
    data = pd.read_csv(dataset, float_precision="round_trip")
    rows, samples = [], []
    artifact_hashes = {}

    for design, graph in sorted(graphs.items()):
        test = data[data["design"] == design].copy()
        folder = ROOT / "results/xgboost_residual_v1" / design
        report = json.loads((folder / "metrics.json").read_text())
        assert report["dataset_sha256"] == EXPECTED_SHA
        assert report["target"] == "clock_period_ns - slack_ns"
        preprocessing = joblib.load(folder / "preprocessing.joblib")
        booster = xgb.Booster()
        booster.load_model(folder / "model.ubj")
        booster.set_param({"device": "cuda:0", "nthread": 4})
        features = test[report["features"]]
        clocks = test["clock_period_ns"].to_numpy(dtype=np.float64)

        def xgb_predict():
            start = perf_counter()
            encoded = preprocessing.transform(features).astype(np.float32)
            matrix = xgb.DMatrix(encoded, nthread=4)
            preparation_ms = (perf_counter() - start) * 1000
            residual = booster.predict(matrix)
            return clocks - residual, preparation_ms

        expected = expected_predictions(
            folder, design, test["node"].tolist()
        )
        row, measured = measure(
            xgb_predict, expected, design, "xgboost_residual", None, len(test)
        )
        device = json.loads(booster.save_config())[
            "learner"
        ]["generic_param"]["device"]
        assert device.startswith("cuda"), f"XGBoost fell back to {device}"
        rows.append(row)
        samples.extend(measured)
        artifact_hashes[f"xgboost/{design}"] = {
            name: sha(folder / name)
            for name in ("model.ubj", "preprocessing.joblib", "predictions.csv")
        }
        del booster, preprocessing

        endpoint_names = [
            graph["node_ids"][i] for i in graph["endpoint_indices"]
        ]

        for seed in (42, 43, 44):
            folder = (
                ROOT / "results/gnn_repaired_v1"
                / f"seed_{seed}" / design
            )
            prep = joblib.load(folder / "preprocessing.joblib")
            assert prep["dataset_sha256"] == EXPECTED_SHA
            assert prep["train_designs"] == sorted(set(graphs) - {design})
            for key, value in prep["schema"].items():
                assert graph[key] == value

            checkpoint = torch.load(
                folder / "model.pt", map_location="cpu", weights_only=True
            )
            model = EndpointGraphSAGE(**checkpoint["architecture"]).cuda()
            model.load_state_dict(checkpoint["state_dict"])
            model.eval()

            @torch.inference_mode()
            def gnn_predict():
                start = perf_counter()
                categories = prep["categories"].transform(
                    np.asarray(graph["node_categories"], dtype=object)
                )
                numeric = prep["numeric"].transform(
                    np.asarray(graph["node_numeric"], dtype=np.float64)
                )
                raw_constraints = np.asarray(
                    graph["endpoint_constraints"], dtype=np.float64
                )
                constraints = prep["constraints"].transform(raw_constraints)
                x = np.concatenate(
                    [categories, numeric], axis=1
                ).astype(np.float32)

                edges = torch.tensor(
                    graph["edges"], dtype=torch.long
                ).reshape(-1, 2).T.contiguous()
                register_mask = torch.zeros(len(x), dtype=torch.bool)
                register_mask[graph["register_indices"]] = True
                inputs = {
                    "x": torch.from_numpy(x),
                    "edge_index": edges,
                    "register_mask": register_mask,
                    "endpoint_indices": torch.tensor(
                        graph["endpoint_indices"], dtype=torch.long
                    ),
                    "endpoint_constraints": torch.from_numpy(
                        constraints.astype(np.float32)
                    ),
                }
                clock_index = graph["constraint_names"].index("clock_period_ns")
                clock = raw_constraints[:, clock_index]
                preparation_ms = (perf_counter() - start) * 1000

                gpu_inputs = {k: v.cuda() for k, v in inputs.items()}
                residual = model(**gpu_inputs).cpu().numpy().astype(np.float64)
                return clock - residual, preparation_ms

            expected = expected_predictions(folder, design, endpoint_names)
            row, measured = measure(
                gnn_predict, expected, design, "gnn", seed, len(endpoint_names)
            )
            rows.append(row)
            samples.extend(measured)
            artifact_hashes[f"gnn/{seed}/{design}"] = {
                name: sha(folder / name)
                for name in ("model.pt", "preprocessing.joblib", "predictions.csv")
            }
            del model, checkpoint, prep

    output = ROOT / "results/gnn_repaired_v1/comparison"
    output.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(output / "inference_benchmark.csv", index=False)
    pd.DataFrame(samples).to_csv(output / "inference_samples.csv", index=False)
    metadata = {
        "dataset_sha256": EXPECTED_SHA,
        "script_sha256": sha(Path(__file__)),
        "graph_manifest_sha256": sha(
            ROOT / "data/gnn_repaired_v1/manifest.json"
        ),
        "gpu": torch.cuda.get_device_name(0),
        "versions": {
            "torch": torch.__version__,
            "torch_geometric": torch_geometric.__version__,
            "xgboost": xgb.__version__,
            "cuda": torch.version.cuda,
        },
        "warmups": WARMUPS,
        "repeats": REPEATS,
        "scope": (
            "In-memory raw features through host slack predictions; includes "
            "preprocessing, input packing, transfers, inference and reconstruction"
        ),
        "excluded": (
            "File reading, model loading, netlist feature extraction, "
            "data-edge extraction and OpenSTA"
        ),
        "preparation": {
            "xgboost": "Feature encoding and fresh DMatrix construction",
            "gnn": "Feature encoding/scaling and fresh CPU graph tensor packing",
        },
        "prediction_stage": (
            "Remaining work including device transfers, prediction to host "
            "and slack reconstruction; not kernel-only timing"
        ),
        "execution_order": "Sorted designs; XGBoost then GNN seeds 42, 43, 44",
        "prediction_checks": "Every measured prediction matched saved results",
        "note": (
            "Stage medians need not sum to the total median. "
            "This benchmark does not establish end-to-end STA speedup."
        ),
        "artifact_hashes": artifact_hashes,
    }
    (output / "inference_metadata.json").write_text(
        json.dumps(metadata, indent=2, allow_nan=False) + "\n"
    )
    print("PASS: benchmarked 13 XGBoost and 39 GNN models")
    print("Saved:", output)


if __name__ == "__main__":
    main()