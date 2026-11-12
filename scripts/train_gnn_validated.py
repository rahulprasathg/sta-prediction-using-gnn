"""Nested whole-design epoch selection, followed by three independent refits."""
import argparse
import json
import random
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import torch
import torch_geometric

from gnn_data import EXPECTED_SHA, fit_preprocessing, load_graphs, tensorize
from gnn_model import EndpointGraphSAGE
from train_gnn import ROOT, metrics, require, sha

EPOCHS = (100, 200, 400, 800)
SEEDS = (42, 43, 44)
OUT = ROOT / "results/gnn_validated_v2"
PROTOCOL = ROOT / "docs/GNN_VALIDATION_V2.md"


def write(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def splits(designs, outer):
    pool = sorted(set(designs) - {outer})
    require(len(pool) == 12, "Expected 12 outer-training designs")
    shuffled = pool.copy()
    random.Random(20261030).shuffle(shuffled)
    return [(sorted(set(pool) - set(shuffled[k::3])), sorted(shuffled[k::3]))
            for k in range(3)]


def setup(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def prepare(graphs, names, prep):
    result = {}
    for name in names:
        batch = tensorize(graphs[name], prep)
        batch["inputs"] = {k: v.cuda() for k, v in batch["inputs"].items()}
        batch["target_residual"] = batch["target_residual"].cuda()
        result[name] = batch
    return result


def fresh(training, seed):
    setup(seed)
    dimension = next(iter(training.values()))["inputs"]["x"].shape[1]
    architecture = dict(input_dim=dimension, constraint_dim=3,
                        hidden_dim=64, num_layers=3)
    model = EndpointGraphSAGE(**architecture).cuda()
    return model, torch.optim.Adam(model.parameters(), lr=0.001), architecture


def train_epoch(model, optimizer, training):
    model.train()
    optimizer.zero_grad(set_to_none=True)
    count = sum(len(b["target_residual"]) for b in training.values())
    total = torch.zeros((), device="cuda", dtype=torch.float64)
    for name in sorted(training):
        batch = training[name]
        error = (model(**batch["inputs"]) - batch["target_residual"]).square().sum()
        (error / count).backward()
        total += error.detach().double()
    require(torch.isfinite(total).item(), "Non-finite training loss")
    finite = torch.stack([torch.isfinite(p.grad).all() for p in model.parameters()
                          if p.grad is not None]).all()
    require(finite.item() and all(p.grad is not None for p in model.parameters()),
            "Non-finite or missing gradients")
    optimizer.step()
    return total.item() / count


@torch.inference_mode()
def predict(model, batch):
    model.eval()
    residual = model(**batch["inputs"]).cpu().numpy().astype(np.float64)
    predicted = batch["clock_period_ns"] - residual
    require(np.isfinite(predicted).all(), "Non-finite predictions")
    return predicted


def select(graphs, outer, folder, provenance):
    selection_path = folder / "selection.json"
    if selection_path.exists():
        saved = json.loads(selection_path.read_text())
        require(saved["provenance"] == provenance, "Selection provenance changed")
        return saved["selected_epochs"]
    histories = []
    all_scores = {epoch: [] for epoch in EPOCHS}
    for fold, (train, validation) in enumerate(splits(graphs, outer)):
        require(outer not in train + validation and not set(train) & set(validation),
                "Split leakage")
        prep = fit_preprocessing(graphs, train, expected_design_count=8)
        require(prep["train_designs"] == train, "Preprocessing leakage")
        training = prepare(graphs, train, prep)
        validating = prepare(graphs, validation, prep)
        model, optimizer, _ = fresh(training, 42)
        start = perf_counter()
        for epoch in range(1, max(EPOCHS) + 1):
            train_mse = train_epoch(model, optimizer, training)
            if epoch in EPOCHS:
                scores = {name: metrics(batch["slack_ns"], predict(model, batch))["mae_ns"]
                          for name, batch in validating.items()}
                all_scores[epoch].extend(scores.values())
                histories.append(dict(inner_fold=fold, epoch=epoch, train_mse_ns2=train_mse,
                                      train_designs=train, validation_designs=validation,
                                      validation_mae_ns=scores))
                print(f"{outer} inner={fold} epoch={epoch} validation macro MAE="
                      f"{np.mean(list(scores.values())):.6f}", flush=True)
            elif epoch % 100 == 0:
                print(f"{outer} inner={fold} epoch={epoch} training RMSE={np.sqrt(train_mse):.6f}",
                      flush=True)
        write(folder / f"inner_fold_{fold}.json",
              dict(provenance=provenance, seconds=perf_counter()-start,
                   history=[h for h in histories if h["inner_fold"] == fold]))
        del training, validating, model, optimizer, prep
    require(all(len(values) == 12 for values in all_scores.values()), "Missing validation scores")
    means = {epoch: float(np.mean(values)) for epoch, values in all_scores.items()}
    chosen = min(EPOCHS, key=lambda epoch: (means[epoch], epoch))
    write(selection_path, dict(provenance=provenance, outer_test_design=outer,
                              selected_epochs=chosen, macro_mae_by_epoch=means,
                              history=histories))
    print(f"{outer}: SELECTED {chosen} epochs using inner validation only", flush=True)
    return chosen


def refit(graphs, outer, epochs, seed, folder, provenance):
    destination = folder / f"seed_{seed}"
    if (destination / "metrics.json").exists():
        saved = json.loads((destination / "metrics.json").read_text())
        require(saved["provenance"] == provenance and saved["epochs"] == epochs,
                "Completed run does not match current experiment")
        print(f"{outer} seed={seed}: already complete", flush=True)
        return
    destination.mkdir(exist_ok=True)
    names = sorted(set(graphs) - {outer})
    prep = fit_preprocessing(graphs, names)
    training = prepare(graphs, names, prep)
    model, optimizer, architecture = fresh(training, seed)
    history = []
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    for epoch in range(1, epochs+1):
        mse = train_epoch(model, optimizer, training)
        history.append(dict(epoch=epoch, train_mse_ns2=mse))
        if epoch % 100 == 0:
            print(f"{outer} refit seed={seed} epoch={epoch}/{epochs}", flush=True)
    torch.cuda.synchronize()
    fit_seconds = perf_counter()-start
    peak = torch.cuda.max_memory_allocated()/2**20
    # No outer-test tensor or label is used until all fitting is finished.
    test = prepare(graphs, [outer], prep)[outer]
    predicted = predict(model, test)
    checkpoint = dict(architecture=architecture,
                      state_dict={k: v.detach().cpu() for k, v in model.state_dict().items()})
    torch.save(checkpoint, destination / "model.pt")
    joblib.dump(prep, destination / "preprocessing.joblib")
    restored = EndpointGraphSAGE(**architecture).cuda()
    restored.load_state_dict(torch.load(destination / "model.pt", weights_only=True)["state_dict"])
    np.testing.assert_allclose(predict(restored, test), predicted, rtol=1e-6, atol=1e-6)
    pd.DataFrame(dict(design=outer, node=test["endpoint_names"], slack_ns=test["slack_ns"],
                      predicted_slack_ns=predicted)).to_csv(destination / "predictions.csv", index=False)
    pd.DataFrame(history).to_csv(destination / "training_history.csv", index=False)
    write(destination / "metrics.json", dict(
        provenance=provenance, test_design=outer, seed=seed, epochs=epochs,
        train_designs=names, test_endpoints=len(predicted), architecture=architecture,
        fit_seconds=fit_seconds, peak_training_allocated_gpu_mib=peak,
        fit_timing_scope="Cached GPU graph training, excludes preparation and evaluation",
        gnn=metrics(test["slack_ns"], predicted), saved_weight_prediction_check="passed"))
    print(f"{outer} seed={seed}: SAVED", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--design", choices=["all", "gcd"], default="all")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    require(torch.cuda.is_available(), "CUDA required")
    torch.set_num_threads(4)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    graphs = load_graphs()
    provenance = dict(dataset_sha256=EXPECTED_SHA, protocol_sha256=sha(PROTOCOL),
                      graph_manifest_sha256=sha(ROOT/"data/gnn_repaired_v1/manifest.json"),
                      source_hashes={name: sha(ROOT/"scripts"/name) for name in
                                     ("gnn_data.py", "gnn_model.py", "train_gnn_validated.py")},
                      torch=str(torch.__version__), pyg=torch_geometric.__version__,
                      cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0))
    for outer in graphs:
        folds = splits(graphs, outer)
        require(sorted(n for _, validation in folds for n in validation) ==
                sorted(set(graphs)-{outer}), "Validation coverage mismatch")
        for train, validation in folds:
            require(len(train)==8 and len(validation)==4 and not set(train)&set(validation)
                    and outer not in train+validation, "Invalid inner fold")
    # Test fit isolation by making every non-training feature/label unusable.
    train, validation = splits(graphs, "gcd")[0]
    restricted = {name: graphs[name] if name in train else None for name in graphs}
    prep = fit_preprocessing(restricted, train, expected_design_count=8)
    require(int(prep["numeric"].n_samples_seen_) ==
            sum(len(graphs[n]["node_ids"]) for n in train), "Scaler fitted on wrong nodes")
    training = prepare(graphs, [train[0]], prep)
    model, optimizer, _ = fresh(training, 42)
    train_epoch(model, optimizer, training)
    del training, model, optimizer, prep
    print("PASS: all nested splits, preprocessing isolation and GPU optimizer smoke test", flush=True)
    if args.check_only:
        return
    OUT.mkdir(exist_ok=True)
    for outer in sorted(graphs) if args.design == "all" else [args.design]:
        folder = OUT / outer
        folder.mkdir(exist_ok=True)
        chosen = select(graphs, outer, folder, provenance)
        for seed in SEEDS:
            refit(graphs, outer, chosen, seed, folder, provenance)
    print("PASS: requested nested validation and refits completed", flush=True)


if __name__ == "__main__":
    main()
