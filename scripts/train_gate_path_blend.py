"""Add gate-family path counts to the squared-error endpoint tree."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from xgboost import XGBRegressor

from gnn_data import load_graphs, tensorize
from train_gnn_standardized import score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/gate_path_blend_v1"
SEEDS = (42, 43, 44)


def path_features(graph):
    """Longest upstream path proxies in unitless gate/load units, cut at registers."""
    from collections import deque
    edges = graph['edges']
    cells = [row[graph['categorical_names'].index('cell_type')] for row in graph['node_categories']]
    size = len(cells)
    registers = np.zeros(size, dtype=bool)
    registers[graph['register_indices']] = True
    successors = [[] for _ in cells]
    degree = np.zeros(size, dtype=int)
    fanout = np.zeros(size, dtype=int)
    for source, dest in edges:
        fanout[source] += 1
        if not registers[dest]:
            successors[source].append(dest)
            degree[dest] += 1
    strength = np.array([int(suffix) if suffix.isdigit() else 1 for suffix in (cell.rsplit('_X', 1)[-1] for cell in cells)])
    cost = np.column_stack([np.log1p(fanout / strength), np.ones(size) + fanout / strength])
    # Each column is the maximum count of that family on any upstream path.
    families = [('MUX',), ('XOR','XNOR'), ('AOI','OAI'), ('AND','NAND'), ('OR','NOR'), ('BUF','INV','CLKBUF')]
    counts = np.array([[float(cell.startswith(prefixes)) for prefixes in families] for cell in cells])
    cost = np.column_stack([cost, counts])
    arrival = np.zeros_like(cost)
    queue = deque(np.flatnonzero(degree == 0))
    seen = 0
    while queue:
        source = queue.popleft()
        seen += 1
        message = arrival[source] + cost[source]
        for dest in successors[source]:
            arrival[dest] = np.maximum(arrival[dest], message)
            degree[dest] -= 1
            if degree[dest] == 0:
                queue.append(dest)
    assert seen == size
    # Capture incoming paths at registers after computing all launch messages.
    captured = arrival.copy()
    for source, dest in edges:
        if registers[dest]:
            captured[dest] = np.maximum(captured[dest], arrival[source] + cost[source])
    return captured[graph['endpoint_indices']].astype(np.float32)


def main():
    graphs = load_graphs()
    OUT.mkdir(exist_ok=False)
    torch.set_num_threads(4)
    params = dict(n_estimators=300, max_depth=4, learning_rate=.05, tree_method="hist",
                  random_state=42, n_jobs=4, objective="reg:squarederror")
    (OUT / "protocol.json").write_text(json.dumps(dict(params=params, tree_weight=.9,
        hybrid_weight=.1, seeds=SEEDS, evaluation="13 whole-design holdouts; fixed settings"), indent=2))
    paths = {name: path_features(graph) for name, graph in graphs.items()}
    tables, folds = [], []
    for design in sorted(graphs):
        train = sorted(set(graphs) - {design})
        prep = joblib.load(ROOT / "results/gnn_skip_v1/seed_42" / design / "preprocessing.joblib")
        assert sorted(prep["train_designs"]) == train
        batches = [tensorize(graphs[n], prep) for n in train + [design]]
        features = [torch.cat([b["inputs"]["x"][b["inputs"]["endpoint_indices"]],
                               b["inputs"]["endpoint_constraints"]], dim=1).numpy() for b in batches]
        features = [np.column_stack([x, paths[n]]) for x, n in zip(features, train + [design])]
        model = XGBRegressor(**params)
        model.fit(np.concatenate(features[:-1]), np.concatenate([b["target_residual"].numpy() for b in batches[:-1]]))
        test = batches[-1]
        frame = pd.read_csv(ROOT / "results/gnn_boosted_readout_v1" / f"{design}_predictions.csv").set_index("node")
        assert frame.index.is_unique and set(frame.index) == set(test["endpoint_names"])
        frame = frame.loc[test["endpoint_names"]]
        np.testing.assert_allclose(frame.slack_ns, test["slack_ns"], rtol=0, atol=1e-9)
        result = frame[["design", "slack_ns"]].copy()
        result["load_path_tree"] = test["clock_period_ns"] - model.predict(features[-1])
        previous = pd.read_csv(ROOT / 'results/load_path_blend_v1' / f'{design}_predictions.csv').set_index('node').loc[result.index]
        np.testing.assert_allclose(previous.slack_ns, result.slack_ns, atol=1e-9, rtol=0)
        for seed in SEEDS:
            result[f"previous_{seed}"] = previous[f"candidate_{seed}"]
            result[f"candidate_{seed}"] = .9*result.load_path_tree + .1*frame[f"hybrid_{seed}"]
        model.save_model(OUT / f"{design}.ubj")
        result.to_csv(OUT / f"{design}_predictions.csv")
        tables.append(result.reset_index())
        for name in result.columns[2:]:
            folds.append(dict(design=design, model=name, **score(result.slack_ns, result[name])))
    pooled = pd.concat(tables)
    assert len(pooled) == 19686 and not pooled.duplicated(["design","node"]).any()
    fold_table = pd.DataFrame(folds)
    fold_table.to_csv(OUT / "fold_metrics.csv", index=False)
    summary = [dict(model=n, macro_mae_ns=fold_table.loc[fold_table.model==n,"mae_ns"].mean(),
                    **score(pooled.slack_ns, pooled[n])) for n in result.columns[2:]]
    (OUT / "results.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
