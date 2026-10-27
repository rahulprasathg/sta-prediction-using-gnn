"""Prepare checked, unencoded graph inputs for the repaired GNN comparison."""
import csv
import hashlib
import json
import math
from pathlib import Path

import networkx as nx

from build_endpoint_graph import build_endpoint_graph
from extract_structural_features import FLOPS
from parse_netlist import OUTPUT_PINS, build_nets, parse_aliases, parse_cells

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/repaired_v1"
OUTPUT = ROOT / "data/gnn_repaired_v1"
BASELINE = ROOT / "results/xgboost_residual_v1"
EXPECTED_SHA = (
    "7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c"
)
CONSTRAINTS = [
    "clock_period_ns",
    "configured_input_delay_ns",
    "endpoint_output_delay_ns",
]
CATEGORICAL = ["cell_type", "node_kind"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def read_csv(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def indexed(rows):
    result = {row["node"]: row for row in rows}
    require(len(result) == len(rows), "Duplicate node rows")
    return result


def numbers(row, names):
    values = [float(row[name]) for name in names]
    require(all(math.isfinite(v) for v in values), "Non-finite input")
    return values


def write_json(path, value):
    path.write_text(json.dumps(value, allow_nan=False) + "\n")


def data_graph(netlist):
    text = netlist.read_text()
    cells = parse_cells(text)
    original = build_endpoint_graph(str(netlist))
    graph = nx.DiGraph()
    graph.add_nodes_from(original.nodes(data=True))
    graph.add_edges_from(
        (u, v) for u, v in original.edges()
        if original.nodes[v].get("node_type") == "output"
    )

    filtered = []
    for cell in cells:
        pins = cell["pins"]
        if cell["type"] in FLOPS:
            pins = {
                pin: net for pin, net in pins.items()
                if pin in OUTPUT_PINS or pin == "D"
            }
        filtered.append({**cell, "pins": pins})

    drivers, loads = build_nets(filtered, parse_aliases(text))
    for net, sources in drivers.items():
        for source in sources:
            for target in loads.get(net, []):
                graph.add_edge(source, target)

    require(
        set(graph.edges()).issubset(original.edges()),
        "Unexpected data connection",
    )
    registers = {
        cell["name"] for cell in cells if cell["type"] in FLOPS
    }
    cut = graph.copy()
    cut.remove_edges_from([
        (u, v) for u, v in graph.edges() if u in registers
    ])
    require(nx.is_directed_acyclic_graph(cut), "Combinational cycle")
    return graph, registers


def main():
    dataset = SOURCE / "endpoints.csv"
    require(sha(dataset) == EXPECTED_SHA, "Endpoint dataset hash changed")
    manifest = read_json(SOURCE / "manifest.json")
    validation = read_json(SOURCE / "feature_validation.json")
    require(manifest["status"] == "validated_graphs", "Manifest not validated")
    require(
        validation["status"] == "validated_feature_table",
        "Feature table not validated",
    )
    require(
        validation["dataset_sha256"] == EXPECTED_SHA,
        "Feature validation references another dataset",
    )
    require(
        validation["manifest_sha256"] == sha(SOURCE / "manifest.json"),
        "Manifest differs from feature validation",
    )

    rows = read_csv(dataset)
    designs = sorted({row["design"] for row in rows})
    require(len(rows) == 19686 and len(designs) == 13, "Dataset size mismatch")
    require(
        len({(r["design"], r["node"]) for r in rows}) == len(rows),
        "Duplicate endpoint identities",
    )
    require(set(designs) == set(manifest["designs"]), "Design set mismatch")

    reference = read_json(BASELINE / designs[0] / "metrics.json")
    features = reference["features"]
    require(set(CONSTRAINTS + CATEGORICAL) <= set(features), "Missing features")
    structural_numeric = [
        name for name in features
        if name not in CONSTRAINTS + CATEGORICAL
    ]

    # Check every baseline fold before preparing graph files.
    for design in designs:
        metrics = read_json(BASELINE / design / "metrics.json")
        require(metrics["dataset_sha256"] == EXPECTED_SHA, "Baseline hash mismatch")
        require(metrics["features"] == features, "Baseline feature mismatch")
        require(metrics["test_design"] == design, "Baseline test-design mismatch")
        require(
            set(metrics["train_designs"]) == set(designs) - {design},
            "Baseline split mismatch",
        )
        require(
            metrics["target"] == "clock_period_ns - slack_ns",
            "Baseline target mismatch",
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    records = {}

    for design in designs:
        folder = SOURCE / design
        evidence = validation["designs"][design]
        paths = {
            "graph": folder / "labeled_graph.json",
            "structural": folder / "structural_features_v3.csv",
            "constraints": folder / "constraint_features.csv",
        }
        for kind, path in paths.items():
            require(
                sha(path) == evidence[f"{kind}_sha256"],
                f"{design}: {kind} hash mismatch",
            )

        netlist = Path(manifest["designs"][design]["sources"]["netlist"])
        require(
            sha(netlist) == evidence["netlist_sha256"],
            f"{design}: netlist hash mismatch",
        )
        accepted = read_json(paths["graph"])
        require(accepted["directed"] is True, "Expected directed graph")
        require(
            accepted["graph"]["slack_unit"] == "ns"
            and accepted["graph"]["analysis"] == "max",
            "Unexpected label units or analysis",
        )

        accepted_nodes = {node["id"]: node for node in accepted["nodes"]}
        require(len(accepted_nodes) == len(accepted["nodes"]), "Duplicate graph IDs")
        structural = indexed(read_csv(paths["structural"]))
        constraints = indexed(read_csv(paths["constraints"]))
        endpoints = indexed([r for r in rows if r["design"] == design])
        graph, registers = data_graph(netlist)

        require(
            set(graph) == set(accepted_nodes) == set(structural),
            f"{design}: node sets differ",
        )
        accepted_edges = {
            (edge["source"], edge["target"])
            for edge in accepted["edges"]
        }
        require(set(graph.edges()) <= accepted_edges, "Data edge absent from graph")
        labeled = {
            name for name, node in accepted_nodes.items()
            if node.get("is_endpoint") is True
        }
        require(labeled == set(endpoints), "Endpoint identity mismatch")
        require(len(endpoints) == evidence["endpoints"], "Endpoint count mismatch")

        names = sorted(graph)
        indices = {name: i for i, name in enumerate(names)}
        for name in names:
            feature = structural[name]
            require(
                feature["cell_type"] == accepted_nodes[name]["cell_type"],
                "Cell type mismatch",
            )
            require(
                (feature["node_kind"] == "register") == (name in registers),
                "Register classification mismatch",
            )
            require(
                int(feature["data_predecessor_count"]) == graph.in_degree(name)
                and int(feature["data_successor_count"]) == graph.out_degree(name),
                f"{design}/{name}: data degree mismatch",
            )

        endpoint_names = sorted(endpoints)
        for name in endpoint_names:
            row = endpoints[name]
            require(
                float(row["slack_ns"]) == float(accepted_nodes[name]["slack_ns"]),
                "Endpoint label mismatch",
            )
            for key in CATEGORICAL:
                require(row[key] == structural[name][key], "Category mismatch")
            for key in structural_numeric:
                require(
                    float(row[key]) == float(structural[name][key]),
                    f"Structural feature mismatch: {key}",
                )
            for key in CONSTRAINTS:
                require(
                    float(row[key]) == float(constraints[name][key]),
                    f"Constraint mismatch: {key}",
                )

        target_slack = [float(endpoints[n]["slack_ns"]) for n in endpoint_names]
        require(all(math.isfinite(v) for v in target_slack), "Non-finite target")
        endpoint_constraints = [
            numbers(endpoints[n], CONSTRAINTS) for n in endpoint_names
        ]
        require(all(v[0] > 0 for v in endpoint_constraints), "Invalid clock period")

        payload = {
            "design": design,
            "node_ids": names,  # Identity mapping only; never model inputs.
            "categorical_names": CATEGORICAL,
            "numeric_names": structural_numeric,
            "node_categories": [
                [structural[n][key] for key in CATEGORICAL] for n in names
            ],
            "node_numeric": [
                numbers(structural[n], structural_numeric) for n in names
            ],
            "edges": [
                [indices[u], indices[v]] for u, v in sorted(graph.edges())
            ],
            "register_indices": sorted(indices[n] for n in registers),
            "endpoint_indices": [indices[n] for n in endpoint_names],
            "constraint_names": CONSTRAINTS,
            "endpoint_constraints": endpoint_constraints,
            "target_slack_ns": target_slack,
            "dataset_sha256": EXPECTED_SHA,
            "source_hashes": {
                **{kind: sha(path) for kind, path in paths.items()},
                "netlist": sha(netlist),
            },
        }

        destination = OUTPUT / f"{design}.json"
        write_json(destination, payload)
        records[design] = {
            "nodes": len(names),
            "data_edges": graph.number_of_edges(),
            "registers": len(registers),
            "endpoints": len(endpoint_names),
            "file": destination.name,
            "sha256": sha(destination),
        }
        print(design, records[design], flush=True)

    write_json(OUTPUT / "manifest.json", {
        "status": "validated_raw_gnn_inputs",
        "dataset_sha256": EXPECTED_SHA,
        "preprocessing_fitted": False,
        "register_message_rule": "send initial embedding at every layer",
        "designs": records,
    })
    print("PASS: prepared 13 graphs and 19,686 endpoint targets")


if __name__ == "__main__":
    main()