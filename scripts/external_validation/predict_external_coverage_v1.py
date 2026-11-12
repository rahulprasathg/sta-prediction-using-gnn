from pathlib import Path
import hashlib, json, re, sys
import run_external as runner

R = Path("/home/rahul/fyp")
O = R / "results/external_validation_v1"
LOCK = O / "constant_endpoint_policy_v1.json"
d, w = runner.d, runner.w
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
original_make_graph = d.make_graph

def make_graph(netlist, config, schema):
    graph, constraints, coverage = original_make_graph(netlist, config, schema)
    cells = {c["name"]: c for c in d.parse_cells(Path(netlist).read_text())}
    kept, excluded = [], []
    for position, index in enumerate(graph["endpoint_indices"]):
        name = graph["node_ids"][index]
        cell = cells.get(name)
        value = cell["pins"].get("D", "") if cell else ""
        if cell and cell["type"] in d.FLOPS and re.fullmatch(r"1'[bhd][01]", value):
            excluded.append({
                "node": name, "pin": name + ":D", "connection": value,
                "reason": "Constant-driven register D; no variable data timing path"
            })
        else:
            kept.append(position)

    graph["endpoint_indices"] = [graph["endpoint_indices"][i] for i in kept]
    graph["endpoint_constraints"] = [graph["endpoint_constraints"][i] for i in kept]
    coverage["eligible_endpoints_before_constant_D_exclusion"] = coverage["eligible_endpoints"]
    coverage["eligible_endpoints"] = len(kept)
    coverage["excluded_constant_register_D"] = excluded
    # Preserve every register, graph edge and constraint row:
    # excluded D endpoints still have Q launch behavior.
    assert kept
    print("Constant-D endpoint exclusions:", json.dumps(excluded), flush=True)
    return graph, constraints, coverage

def lock():
    w.unscored()
    w.method_check()
    assert not LOCK.exists(), "Coverage policy already locked"
    plan = O / "joint_evaluation_plan.json"
    assert sha(plan) == "585d1eb79cc086e2c9d96840fe2b443deea8a4a6b9cbb814a8595c462a22d4bc"
    data = json.loads(plan.read_text())
    hashes = {str(plan): sha(plan), str(Path(__file__).resolve()): sha(Path(__file__))}
    for circuit in data["circuits"].values():
        hashes.update(circuit["input_hashes"])
    hashes.update(data["gnn"]["artifacts"])
    hashes.update(data["xgboost"]["artifacts"])
    hashes.update(data["inference_source_hashes"])
    for name, expected in hashes.items():
        assert sha(Path(name)) == expected, "Changed input: " + name
    LOCK.write_text(json.dumps({
        "policy": "Exclude directly constant-driven register D endpoints from both models and scoring; retain registers, Q launches and all graph connectivity",
        "selection": "Netlist-only; no STA labels or prediction errors used",
        "reporting": "Record excluded endpoint identities and coverage counts; undefined slack is not assigned a numeric target",
        "scope": "All six validation circuits; earlier successful graphs retain their existing coverage",
        "hashes": hashes
    }, indent=2) + "\n")
    print("CONSTANT-ENDPOINT COVERAGE POLICY LOCKED", sha(LOCK))

def predict(name):
    assert name in runner.NAMES
    w.unscored()
    w.method_check()
    record = json.loads(LOCK.read_text())
    for path, expected in record["hashes"].items():
        assert sha(Path(path)) == expected, "Changed locked input: " + path
    folder = O / name
    assert (folder / "preparation_audit.json").exists()
    d.make_graph = make_graph
    d.infer(
        folder / "post_repair.v", folder / "constraint.sdc",
        w.PROFILE, folder / "post_repair.spef",
        w.MODEL, folder / "prediction"
    )
    print(name, "XGBOOST PREDICTIONS SAVED; NO LABELS GENERATED", flush=True)

if __name__ == "__main__":
    if sys.argv[1:] == ["lock"]:
        lock()
    elif len(sys.argv) == 3 and sys.argv[1] == "predict":
        predict(sys.argv[2])
    else:
        raise SystemExit("Use: lock | predict CIRCUIT")
