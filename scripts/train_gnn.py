"""Train one whole-design holdout using the fixed GNN protocol."""
import argparse
import hashlib
import json
import random
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
import torch
import torch_geometric

from gnn_data import (
    EXPECTED_SHA, fit_preprocessing, load_graphs, tensorize,
)
from gnn_model import EndpointGraphSAGE

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def metrics(actual, predicted):
    error = np.asarray(predicted) - np.asarray(actual)
    absolute = np.abs(error)
    return {
        "mae_ns": float(absolute.mean()),
        "rmse_ns": float(np.sqrt(np.mean(error ** 2))),
        "p95_absolute_error_ns": float(np.percentile(absolute, 95)),
        "max_absolute_error_ns": float(absolute.max()),
        "mean_signed_error_ns": float(error.mean()),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-design", required=True)
    parser.add_argument("--seed", type=int, choices=[42, 43, 44], default=42)
    args = parser.parse_args()

    protocol_path = ROOT / "docs/GNN_COMPARISON_PROTOCOL.md"
    require(protocol_path.is_file(), f"Missing protocol: {protocol_path}")
    protocol_sha256 = sha(protocol_path)

    require(torch.cuda.is_available(), "CUDA unavailable")
    torch.set_num_threads(4)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False

    graphs = load_graphs()
    require(args.test_design in graphs, "Unknown test design")
    train_designs = sorted(set(graphs) - {args.test_design})
    output = (
        ROOT / "results/gnn_repaired_v1"
        / f"seed_{args.seed}" / args.test_design
    )
    require(not output.exists(), f"Output already exists: {output}")

    preprocessing = fit_preprocessing(graphs, train_designs)
    training = {
        name: tensorize(graphs[name], preprocessing)
        for name in train_designs
    }
    total_endpoints = sum(
        len(batch["target_residual"]) for batch in training.values()
    )
    input_dim = next(iter(training.values()))["inputs"]["x"].shape[1]
    architecture = {
        "input_dim": input_dim,
        "constraint_dim": 3,
        "hidden_dim": 64,
        "num_layers": 3,
    }
    model = EndpointGraphSAGE(**architecture).cuda()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    epochs = 200
    history = []

    print(
        f"Test={args.test_design}; seed={args.seed}; "
        f"training endpoints={total_endpoints}; GPU={torch.cuda.get_device_name(0)}",
        flush=True,
    )
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    model.train()

    for epoch in range(1, epochs + 1):
        optimizer.zero_grad(set_to_none=True)
        squared_error_sum = 0.0

        # Accumulate gradients one graph at a time to bound GPU memory.
        # One optimizer update uses equal weight for every training endpoint.
        for design in train_designs:
            batch = training[design]
            inputs = {k: v.cuda() for k, v in batch["inputs"].items()}
            target = batch["target_residual"].cuda()
            prediction = model(**inputs)
            require(prediction.shape == target.shape, "Prediction shape mismatch")
            squared_error = (prediction - target).square().sum()
            require(
                torch.isfinite(squared_error).item(),
                f"Non-finite loss: epoch {epoch}, design {design}",
            )
            (squared_error / total_endpoints).backward()
            squared_error_sum += squared_error.detach().item()
            del inputs, target, prediction, squared_error

        for name, parameter in model.named_parameters():
            require(
                parameter.grad is not None
                and torch.isfinite(parameter.grad).all().item(),
                f"Missing/non-finite gradient: {name}",
            )
        optimizer.step()

        train_mse = squared_error_sum / total_endpoints
        history.append({"epoch": epoch, "train_mse_ns2": train_mse})
        if epoch == 1 or epoch % 20 == 0:
            print(
                f"Epoch {epoch:3d}/{epochs}: "
                f"training RMSE={np.sqrt(train_mse):.6f} ns",
                flush=True,
            )

    torch.cuda.synchronize()
    fit_seconds = perf_counter() - start
    peak_training_mib = torch.cuda.max_memory_allocated() / 2**20

    # Held-out labels are first used for evaluation after training finishes.
    test = tensorize(graphs[args.test_design], preprocessing)
    test_inputs = {k: v.cuda() for k, v in test["inputs"].items()}
    model.eval()
    with torch.no_grad():
        residual = model(**test_inputs).cpu().numpy().astype(np.float64)
    predicted_slack = test["clock_period_ns"] - residual
    require(np.isfinite(predicted_slack).all(), "Non-finite test predictions")

    # Verify that comparison uses the same endpoint identities and labels.
    baseline_folder = ROOT / "results/xgboost_residual_v1" / args.test_design
    baseline_report = json.loads((baseline_folder / "metrics.json").read_text())
    require(
        baseline_report["dataset_sha256"] == EXPECTED_SHA,
        "Baseline dataset mismatch",
    )
    require(
        sorted(baseline_report["train_designs"]) == train_designs,
        "Baseline split mismatch",
    )
    baseline = pd.read_csv(
        baseline_folder / "predictions.csv", float_precision="round_trip"
    )
    require(
        not baseline.duplicated(["design", "node"]).any(),
        "Duplicate baseline predictions",
    )
    require(
        set(baseline["design"]) == {args.test_design}
        and set(baseline["node"]) == set(test["endpoint_names"]),
        "Baseline endpoint mismatch",
    )
    baseline = baseline.set_index("node").loc[test["endpoint_names"]]
    np.testing.assert_allclose(
        baseline["slack_ns"].to_numpy(), test["slack_ns"],
        rtol=0, atol=1e-9,
    )
    require(
        np.isfinite(baseline["predicted_slack_ns"]).all(),
        "Non-finite baseline predictions",
    )

    output.mkdir(parents=True, exist_ok=False)
    checkpoint = {
        "architecture": architecture,
        "state_dict": {
            k: v.detach().cpu().clone()
            for k, v in model.state_dict().items()
        },
    }
    torch.save(checkpoint, output / "model.pt")
    joblib.dump(preprocessing, output / "preprocessing.joblib")

    # Check the saved weights reproduce the predictions.
    saved = torch.load(
        output / "model.pt", map_location="cpu", weights_only=True
    )
    restored = EndpointGraphSAGE(**saved["architecture"]).cuda()
    restored.load_state_dict(saved["state_dict"])
    restored.eval()
    with torch.no_grad():
        reloaded = restored(**test_inputs).cpu().numpy()
    np.testing.assert_allclose(reloaded, residual, rtol=1e-6, atol=1e-6)

    pd.DataFrame({
        "design": args.test_design,
        "node": test["endpoint_names"],
        "slack_ns": test["slack_ns"],
        "predicted_slack_ns": predicted_slack,
        "absolute_error_ns": np.abs(predicted_slack - test["slack_ns"]),
    }).to_csv(output / "predictions.csv", index=False)
    pd.DataFrame(history).to_csv(output / "training_history.csv", index=False)

    report = {
        "test_design": args.test_design,
        "seed": args.seed,
        "train_designs": train_designs,
        "train_endpoints": total_endpoints,
        "test_endpoints": len(predicted_slack),
        "dataset_sha256": EXPECTED_SHA,
        "target": "clock_period_ns - slack_ns",
        "prediction_reconstruction": "slack_ns = clock_period_ns - model_output",
        "architecture": architecture,
        "optimizer": {"name": "Adam", "learning_rate": 0.001},
        "epochs": epochs,
        "updates_per_epoch": 1,
        "weighting": "equal weight per labeled endpoint",
        "early_stopping": False,
        "prediction_clipping": False,
        "fit_seconds": fit_seconds,
        "fit_timing_scope": (
            "training loop including graph transfers and gradient checks; "
            "excludes loading, preprocessing, and evaluation"
        ),
        "peak_training_allocated_gpu_mib": peak_training_mib,
        "training_device": torch.cuda.get_device_name(0),
        "parameter_count": sum(p.numel() for p in model.parameters()),
        "gnn": metrics(test["slack_ns"], predicted_slack),
        "xgboost_residual": metrics(
            test["slack_ns"], baseline["predicted_slack_ns"].to_numpy()
        ),
        "saved_weight_prediction_check": "passed",
        "versions": {
            "torch": torch.__version__,
            "torch_geometric": torch_geometric.__version__,
            "cuda": torch.version.cuda,
            "numpy": np.__version__,
            "sklearn": sklearn.__version__,
        },
        "determinism": (
            "seeds fixed; TF32 disabled; deterministic algorithms not enforced"
        ),
        "source_hashes": {
            name: sha(ROOT / "scripts" / name)
            for name in ("gnn_model.py", "gnn_data.py", "train_gnn.py")
        },
        "graph_manifest_sha256": sha(ROOT / "data/gnn_repaired_v1/manifest.json"),
        "protocol_sha256": protocol_sha256,
        "scope": "Exploratory whole-design holdout; violation recall unassessed",
    }
    (output / "metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(json.dumps(report, indent=2, allow_nan=False))
    print(f"Saved: {output}", flush=True)


if __name__ == "__main__":
    main()