"""Verify completed experiments and print the full, aligned comparison as JSON."""
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
from gnn_path_data import load_graphs, tensorize
from gnn_output_offset_data import tensorize as offset_tensorize
from gnn_leaky_model import EndpointGraphSAGE
from gnn_max_model import EndpointGraphSAGE as MaxGraphSAGE

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (42, 43, 44)
MODELS = {
    "l1_leaky_gnn": "gnn_l1_leaky_v1",
    "balanced_gnn": "gnn_balanced_v1",
    "late_decay_gnn": "gnn_late_decay_v1",
    "l1_l2_gnn": "gnn_l1_l2_v1",
    "l1_small_gnn": "gnn_l1_small_v1",
    "l1_deep_gnn": "gnn_l1_deep_v1",
    "l1_gnn": "gnn_l1_v1",
    "decay_gnn": "gnn_decay_v1",
    "offset_gnn": "gnn_output_offset_v1",
    "path_gnn": "gnn_path_v1",
    "robust_gnn": "gnn_robust_v1",
    "max_gnn": "gnn_max_v1",
    "skip_gnn": "gnn_skip_v1",
    "standardized_gnn": "gnn_standardized_v1",
    "original_gnn": "gnn_repaired_v1",
    "xgboost": "xgboost_residual_v1",
}

def metrics(error):
    return {
        "mae_ns": float(np.abs(error).mean()),
        "rmse_ns": float(np.sqrt(np.mean(error ** 2))),
        "within_100ps_percent": float(100 * np.mean(np.abs(error) <= .1)),
    }

def main():
    torch.set_num_threads(4)
    graphs = load_graphs()
    folds, aggregates = [], []
    verified_artifacts = 0
    replayed_models = 0
    for seed in SEEDS:
        for model_name, directory in MODELS.items():
            errors = []
            model_folds = []
            for design in sorted(graphs):
                folder = ROOT / "results" / directory
                if model_name != "xgboost":
                    folder = folder / f"seed_{seed}"
                folder = folder / design
                table = pd.read_csv(folder / "predictions.csv").set_index(["design", "node"])
                reference = pd.read_csv(
                    ROOT / "results/gnn_path_v1" / f"seed_{seed}" / design / "predictions.csv"
                ).set_index(["design", "node"])
                assert table.index.is_unique and set(table.index) == set(reference.index)
                table = table.loc[reference.index]
                np.testing.assert_allclose(table.slack_ns, reference.slack_ns, rtol=0, atol=1e-9)
                if model_name == "l1_leaky_gnn":
                    report = json.loads((folder / "metrics.json").read_text())
                    assert report["saved_prediction_check"] == "passed"
                    assert report["config"]["epochs"] == 200
                    assert report["config"]["threads"] == 4
                    for name, expected in report["artifact_hashes"].items():
                        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == expected
                        verified_artifacts += 1
                    for name, expected in report["config"]["source_hashes"].items():
                        assert hashlib.sha256((ROOT / "scripts" / name).read_bytes()).hexdigest() == expected
                    prep = joblib.load(folder / "preprocessing.joblib")
                    assert sorted(prep["train_designs"]) == sorted(set(graphs) - {design})
                    batch = offset_tensorize(graphs[design], prep)
                    checkpoint = torch.load(folder / "model.pt", map_location="cpu", weights_only=True)
                    model_class = MaxGraphSAGE if model_name == "max_gnn" else EndpointGraphSAGE
                    model = model_class(**checkpoint["architecture"])
                    model.load_state_dict(checkpoint["state_dict"])
                    model.eval()
                    with torch.inference_mode():
                        predicted = batch["slack_reference_ns"] - (
                            model(**batch["inputs"]).numpy() * checkpoint["target_scale"]
                            + checkpoint["target_center"]
                        )
                    saved = table.loc[[(design, node) for node in batch["endpoint_names"]]]
                    np.testing.assert_allclose(saved.predicted_slack_ns, predicted, rtol=1e-5, atol=1e-5)
                    replayed_models += 1
                error = (table.predicted_slack_ns - table.slack_ns).to_numpy()
                assert np.isfinite(error).all()
                values = metrics(error)
                folds.append(dict(seed=seed, model=model_name, design=design, **values))
                model_folds.append(values)
                errors.append(error)
            pooled = np.concatenate(errors)
            assert len(pooled) == 19686
            aggregates.append(dict(
                seed=seed, model=model_name, endpoints=len(pooled),
                **{"pooled_" + key: value for key, value in metrics(pooled).items()},
                **{"macro_" + key: float(np.mean([row[key] for row in model_folds]))
                   for key in model_folds[0]},
            ))
    frame = pd.DataFrame(aggregates)
    summary = {}
    keys = [key for key in frame.columns if key.startswith(("macro_", "pooled_"))]
    for name in MODELS:
        selected = frame[frame.model == name]
        summary[name] = {
            key: {"mean": float(selected[key].mean()), "sample_sd": float(selected[key].std(ddof=1))}
            for key in keys
        }
    baseline = summary["path_gnn"]["pooled_within_100ps_percent"]["mean"]
    comparison = {}
    for name in ("l1_leaky_gnn", "offset_gnn", "robust_gnn", "max_gnn"):
        accuracy = summary[name]["pooled_within_100ps_percent"]["mean"]
        comparison[name] = dict(change_percentage_points=accuracy-baseline,
                                relative_change_percent=100*(accuracy-baseline)/baseline)
    fold_frame = pd.DataFrame(folds)
    design_rates = fold_frame.groupby(["model", "design"]).within_100ps_percent.mean()
    regressions = {
        name: [dict(design=design, change_percentage_points=float(
            design_rates[name, design] - design_rates["path_gnn", design]))
               for design in sorted(graphs)]
        for name in ("l1_leaky_gnn", "offset_gnn", "robust_gnn", "max_gnn")
    }
    print(json.dumps(dict(
        completed_runs_per_experiment=39, verified_artifacts=verified_artifacts,
        replayed_models=replayed_models, per_seed=aggregates, summary=summary,
        change_vs_path=comparison, per_design_change_vs_path=regressions,
        change_vs_offset=dict(
            change_percentage_points=summary['l1_leaky_gnn']['pooled_within_100ps_percent']['mean']-summary['offset_gnn']['pooled_within_100ps_percent']['mean'],
            relative_change_percent=100*(summary['l1_leaky_gnn']['pooled_within_100ps_percent']['mean']/summary['offset_gnn']['pooled_within_100ps_percent']['mean']-1)),
        per_design_change_vs_offset=[dict(design=design, change_percentage_points=float(design_rates['l1_leaky_gnn', design]-design_rates['offset_gnn', design])) for design in sorted(graphs)],
        per_design_change_vs_balanced=[dict(design=design, change_percentage_points=float(design_rates['l1_leaky_gnn', design]-design_rates['balanced_gnn', design])) for design in sorted(graphs)],
        change_vs_decay=dict(change_percentage_points=summary['l1_leaky_gnn']['pooled_within_100ps_percent']['mean']-summary['decay_gnn']['pooled_within_100ps_percent']['mean'], relative_change_percent=100*(summary['l1_leaky_gnn']['pooled_within_100ps_percent']['mean']/summary['decay_gnn']['pooled_within_100ps_percent']['mean']-1)),
        per_design_change_vs_decay=[dict(design=design,change_percentage_points=float(design_rates['l1_leaky_gnn',design]-design_rates['decay_gnn',design])) for design in sorted(graphs)],
        change_vs_l1=dict(change_percentage_points=summary['l1_leaky_gnn']['pooled_within_100ps_percent']['mean']-summary['l1_gnn']['pooled_within_100ps_percent']['mean'], relative_change_percent=100*(summary['l1_leaky_gnn']['pooled_within_100ps_percent']['mean']/summary['l1_gnn']['pooled_within_100ps_percent']['mean']-1)),
        per_design_change_vs_l1=[dict(design=d,change_percentage_points=float(design_rates['l1_leaky_gnn',d]-design_rates['l1_gnn',d])) for d in sorted(graphs)],
        selected_model="l1_leaky_gnn",
        scope="Exploratory reused holdouts. XGBoost repeats are the same baseline, not independent runs."
    ), indent=2, allow_nan=False))

if __name__ == "__main__":
    main()










