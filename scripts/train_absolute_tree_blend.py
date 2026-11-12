"""Test changing only the endpoint tree loss in the fixed 90/10 blend."""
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
OUT = ROOT / "results/absolute_tree_blend_v1"
SEEDS = (42, 43, 44)


def main():
    graphs = load_graphs()
    OUT.mkdir(exist_ok=False)
    torch.set_num_threads(4)
    params = dict(n_estimators=300, max_depth=4, learning_rate=.05, tree_method="hist",
                  random_state=42, n_jobs=4, objective="reg:absoluteerror")
    (OUT / "protocol.json").write_text(json.dumps(dict(params=params, tree_weight=.9,
        hybrid_weight=.1, seeds=SEEDS, evaluation="13 whole-design holdouts; fixed settings"), indent=2))
    tables, folds = [], []
    for design in sorted(graphs):
        train = sorted(set(graphs) - {design})
        prep = joblib.load(ROOT / "results/gnn_skip_v1/seed_42" / design / "preprocessing.joblib")
        assert sorted(prep["train_designs"]) == train
        batches = [tensorize(graphs[n], prep) for n in train + [design]]
        features = [torch.cat([b["inputs"]["x"][b["inputs"]["endpoint_indices"]],
                               b["inputs"]["endpoint_constraints"]], dim=1).numpy() for b in batches]
        model = XGBRegressor(**params)
        model.fit(np.concatenate(features[:-1]), np.concatenate([b["target_residual"].numpy() for b in batches[:-1]]))
        test = batches[-1]
        frame = pd.read_csv(ROOT / "results/gnn_boosted_readout_v1" / f"{design}_predictions.csv").set_index("node")
        assert frame.index.is_unique and set(frame.index) == set(test["endpoint_names"])
        frame = frame.loc[test["endpoint_names"]]
        np.testing.assert_allclose(frame.slack_ns, test["slack_ns"], rtol=0, atol=1e-9)
        result = frame[["design", "slack_ns"]].copy()
        result["absolute_tree"] = test["clock_period_ns"] - model.predict(features[-1])
        for seed in SEEDS:
            result[f"previous_{seed}"] = .9*frame.endpoint_only + .1*frame[f"hybrid_{seed}"]
            result[f"candidate_{seed}"] = .9*result.absolute_tree + .1*frame[f"hybrid_{seed}"]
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
