"""Load checked GNN inputs and fit preprocessing on training designs only."""
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/gnn_repaired_v1"
EXPECTED_SHA = (
    "7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c"
)
SCHEMA_KEYS = ("categorical_names", "numeric_names", "constraint_names")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_graphs():
    manifest = json.loads((DATA / "manifest.json").read_text())
    require(
        manifest["status"] == "validated_raw_gnn_inputs",
        "Graph preparation has not passed",
    )
    require(manifest["dataset_sha256"] == EXPECTED_SHA, "Dataset hash mismatch")
    require(
        sha(ROOT / "data/repaired_v1/endpoints.csv") == EXPECTED_SHA,
        "Source endpoint table changed",
    )

    graphs = {}
    for design, record in sorted(manifest["designs"].items()):
        path = DATA / record["file"]
        require(sha(path) == record["sha256"], f"{design}: graph hash mismatch")
        graph = json.loads(path.read_text())
        require(graph["design"] == design, "Design mismatch")
        require(graph["dataset_sha256"] == EXPECTED_SHA, "Graph dataset mismatch")
        require(len(graph["node_ids"]) == record["nodes"], "Node count mismatch")
        require(
            len(graph["endpoint_indices"]) == record["endpoints"],
            "Endpoint count mismatch",
        )
        graphs[design] = graph

    require(len(graphs) == 13, "Expected 13 designs")
    require(
        sum(len(g["endpoint_indices"]) for g in graphs.values()) == 19686,
        "Expected 19,686 endpoints",
    )
    reference = next(iter(graphs.values()))
    for graph in graphs.values():
        for key in SCHEMA_KEYS:
            require(graph[key] == reference[key], f"Schema mismatch: {key}")
    return graphs


def fit_preprocessing(graphs, train_designs, expected_design_count=12):
    train_designs = sorted(train_designs)
    require(1 <= expected_design_count <= 12, "Invalid training-design count")
    require(
        len(train_designs) == len(set(train_designs)) == expected_design_count,
        f"Expected {expected_design_count} distinct training designs",
    )
    require(set(train_designs) <= set(graphs), "Unknown training design")
    training = [graphs[name] for name in train_designs]

    categories = np.concatenate([
        np.asarray(g["node_categories"], dtype=object) for g in training
    ])
    numeric = np.concatenate([
        np.asarray(g["node_numeric"], dtype=np.float64) for g in training
    ])
    constraints = np.concatenate([
        np.asarray(g["endpoint_constraints"], dtype=np.float64)
        for g in training
    ])
    require(np.isfinite(numeric).all(), "Non-finite structural inputs")
    require(np.isfinite(constraints).all(), "Non-finite constraints")

    return {
        "train_designs": train_designs,
        "dataset_sha256": EXPECTED_SHA,
        "schema": {key: training[0][key] for key in SCHEMA_KEYS},
        "categories": OneHotEncoder(
            handle_unknown="ignore", sparse_output=False
        ).fit(categories),
        "numeric": StandardScaler().fit(numeric),
        "constraints": StandardScaler().fit(constraints),
    }


def tensorize(graph, preprocessing):
    for key in SCHEMA_KEYS:
        require(
            graph[key] == preprocessing["schema"][key],
            f"Preprocessing schema mismatch: {key}",
        )

    categories = preprocessing["categories"].transform(
        np.asarray(graph["node_categories"], dtype=object)
    )
    numeric = preprocessing["numeric"].transform(
        np.asarray(graph["node_numeric"], dtype=np.float64)
    )
    raw_constraints = np.asarray(
        graph["endpoint_constraints"], dtype=np.float64
    )
    constraints = preprocessing["constraints"].transform(raw_constraints)
    x = np.concatenate([categories, numeric], axis=1).astype(np.float32)
    constraints = constraints.astype(np.float32)
    require(np.isfinite(x).all(), "Non-finite transformed node inputs")
    require(np.isfinite(constraints).all(), "Non-finite transformed constraints")

    node_count = len(graph["node_ids"])
    edges = torch.tensor(graph["edges"], dtype=torch.long).reshape(-1, 2).T
    edges = edges.contiguous()
    endpoints = torch.tensor(graph["endpoint_indices"], dtype=torch.long)
    registers = torch.tensor(graph["register_indices"], dtype=torch.long)

    for indices in (edges.flatten(), endpoints, registers):
        require(
            indices.numel() == 0
            or (indices.min().item() >= 0 and indices.max().item() < node_count),
            "Node index out of bounds",
        )
    require(len(set(endpoints.tolist())) == len(endpoints), "Duplicate endpoints")

    register_mask = torch.zeros(node_count, dtype=torch.bool)
    register_mask[registers] = True
    clock_column = graph["constraint_names"].index("clock_period_ns")
    clock = raw_constraints[:, clock_column]
    slack = np.asarray(graph["target_slack_ns"], dtype=np.float64)
    require(len(clock) == len(slack) == len(endpoints), "Target shape mismatch")
    require(np.isfinite(slack).all() and (clock > 0).all(), "Invalid targets")

    # Only this inner dictionary is passed into the model.
    inputs = {
        "x": torch.from_numpy(x),
        "edge_index": edges,
        "register_mask": register_mask,
        "endpoint_indices": endpoints,
        "endpoint_constraints": torch.from_numpy(constraints),
    }
    return {
        "design": graph["design"],
        "inputs": inputs,
        "target_residual": torch.tensor(clock - slack, dtype=torch.float32),
        "clock_period_ns": clock.copy(),
        "slack_ns": slack.copy(),
        "endpoint_names": [
            graph["node_ids"][i] for i in graph["endpoint_indices"]
        ],
    }