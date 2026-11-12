from pathlib import Path
import hashlib, json, sys
import joblib
import numpy as np
import pandas as pd
import torch
import run_external as runner

R = Path("/home/rahul/fyp")
O = R / "results/external_validation_v1"
LOCK = O / "gnn_ensemble_input_lock_v1.json"
sys.path.insert(0, str(R / "scripts"))
from gnn_model import EndpointGraphSAGE

FOLDERS = {
    n: R / "results/independent_validation_v1" / n
    for n in ("fresh_divider16", "fresh_cordic8")
}
FOLDERS.update({n: O / n for n in ("rv32im", "fft64", "fma32", "router5")})
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify(hashes):
    for path, expected in hashes.items():
        assert sha(path) == expected, "Changed locked input: " + str(path)

def create_lock():
    runner.w.unscored()
    runner.w.method_check()
    assert not LOCK.exists(), "GNN input lock already exists"
    plan_path = O / "joint_evaluation_plan.json"
    plan = json.loads(plan_path.read_text())
    coverage_path = O / "constant_endpoint_policy_v1.json"
    supplement_path = O / "fma32_constant_input_supplement_v1.json"
    coverage = json.loads(coverage_path.read_text())
    supplement = json.loads(supplement_path.read_text())
    verify(coverage["hashes"])
    verify(supplement["hashes"])

    hashes = dict(coverage["hashes"])
    hashes.update(supplement["hashes"])
    for path in (plan_path, coverage_path, supplement_path,
                 Path(__file__).resolve(), R / "scripts/gnn_model.py"):
        hashes[str(path)] = sha(path)

    models = sorted(
        path for path in plan["gnn"]["artifacts"]
        if Path(path).name == "model.pt"
    )
    assert len(models) == 39
    hashes.update(plan["gnn"]["artifacts"])

    counts = {}
    for name, folder in FOLDERS.items():
        prediction = folder / "prediction"
        for filename in ("input_graph.json", "predictions.csv", "inference_audit.json"):
            path = prediction / filename
            hashes[str(path)] = sha(path)
        audit = json.loads((prediction / "inference_audit.json").read_text())
        assert audit["labels_read"] is False
        graph = json.loads((prediction / "input_graph.json").read_text())
        assert "target_slack_ns" not in graph
        counts[name] = len(graph["endpoint_indices"])
        assert counts[name] == audit["coverage"]["eligible_endpoints"]

    verify(hashes)
    LOCK.write_text(json.dumps({
        "method": "Equal-weight mean predicted slack from all 39 locked GNN checkpoints",
        "training": False,
        "labels_read": False,
        "models": models,
        "endpoint_counts": counts,
        "hashes": hashes,
    }, indent=2) + "\n")
    print("GNN ENSEMBLE INPUTS LOCKED", sha(LOCK))
    print("Endpoint counts:", counts)

def predict(name):
    assert name in FOLDERS
    runner.w.unscored()
    runner.w.method_check()
    lock = json.loads(LOCK.read_text())
    verify(lock["hashes"])
    assert torch.cuda.is_available(), "CUDA unavailable"
    torch.set_num_threads(4)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False

    folder = FOLDERS[name]
    out = folder / "gnn_prediction"
    assert not out.exists(), "Prediction directory already exists; stop."
    graph = json.loads((folder / "prediction/input_graph.json").read_text())
    assert "target_slack_ns" not in graph
    node_ids = graph["node_ids"]
    endpoints = np.asarray(graph["endpoint_indices"], dtype=np.int64)
    names = [node_ids[i] for i in endpoints]
    xgb = pd.read_csv(folder / "prediction/predictions.csv")
    assert names == xgb["node"].tolist(), "XGBoost/GNN endpoint mismatch"
    assert len(names) == lock["endpoint_counts"][name]

    edge_index = torch.tensor(
        graph["edges"], dtype=torch.long
    ).reshape(-1, 2).T.contiguous().cuda()
    endpoint_indices = torch.from_numpy(endpoints).cuda()
    register_mask = torch.zeros(len(node_ids), dtype=torch.bool)
    register_mask[graph["register_indices"]] = True
    register_mask = register_mask.cuda()
    categories = np.asarray(graph["node_categories"], dtype=object)
    numeric = np.asarray(graph["node_numeric"], dtype=np.float64)
    raw_constraints = np.asarray(graph["endpoint_constraints"], dtype=np.float64)
    clock = raw_constraints[:, graph["constraint_names"].index("clock_period_ns")]

    members = {}
    grouped = {}
    for model_path in lock["models"]:
        path = Path(model_path)
        grouped.setdefault(path.parent.name, []).append(path)

    print(name, "GNN inference on", torch.cuda.get_device_name(0), flush=True)
    for development_design, paths in sorted(grouped.items()):
        previous_preprocessing = None
        x = constraints = None
        for path in sorted(paths):
            preprocessing_path = path.parent / "preprocessing.joblib"
            digest = sha(preprocessing_path)
            if digest != previous_preprocessing:
                prep = joblib.load(preprocessing_path)
                for key in ("categorical_names", "numeric_names", "constraint_names"):
                    assert graph[key] == prep["schema"][key], key
                encoded = np.concatenate([
                    prep["categories"].transform(categories),
                    prep["numeric"].transform(numeric),
                ], axis=1).astype(np.float32)
                scaled = prep["constraints"].transform(raw_constraints).astype(np.float32)
                assert np.isfinite(encoded).all() and np.isfinite(scaled).all()
                x = torch.from_numpy(encoded).cuda()
                constraints = torch.from_numpy(scaled).cuda()
                previous_preprocessing = digest
                del encoded, scaled, prep

            checkpoint = torch.load(path, map_location="cpu", weights_only=True)
            assert checkpoint["architecture"]["input_dim"] == x.shape[1]
            model = EndpointGraphSAGE(**checkpoint["architecture"]).cuda()
            model.load_state_dict(checkpoint["state_dict"])
            model.eval()
            with torch.inference_mode():
                residual = model(
                    x, edge_index, register_mask,
                    endpoint_indices, constraints
                ).cpu().numpy().astype(np.float64)
            assert residual.shape == clock.shape and np.isfinite(residual).all()
            key = path.parent.parent.name + "/" + development_design
            members[key] = clock - residual
            del model, checkpoint, residual

        del x, constraints
        print("Completed checkpoint group:", development_design, flush=True)

    assert len(members) == 39
    mean = np.mean(np.stack(list(members.values()), axis=1), axis=1)
    assert np.isfinite(mean).all()
    out.mkdir()
    pd.DataFrame({"node": names, "predicted_slack_ns": mean}).to_csv(
        out / "predictions.csv", index=False
    )
    pd.DataFrame({"node": names, **members}).to_csv(
        out / "member_predictions.csv", index=False
    )
    (out / "inference_audit.json").write_text(json.dumps({
        "design": name,
        "labels_read": False,
        "training_performed": False,
        "members": 39,
        "endpoints": len(names),
        "device": torch.cuda.get_device_name(0),
        "input_lock_sha256": sha(LOCK),
        "input_graph_sha256": sha(folder / "prediction/input_graph.json"),
        "predictions_sha256": sha(out / "predictions.csv"),
        "member_predictions_sha256": sha(out / "member_predictions.csv"),
        "evaluation_scope": "retrospective" if name.startswith("fresh_") else "prospective",
    }, indent=2) + "\n")
    print(name, "GNN ENSEMBLE PREDICTIONS SAVED:", len(names), "endpoints", flush=True)

if __name__ == "__main__":
    if sys.argv[1:] == ["lock"]:
        create_lock()
    elif len(sys.argv) == 3 and sys.argv[1] == "predict":
        predict(sys.argv[2])
    else:
        raise SystemExit("Use: lock | predict CIRCUIT")
