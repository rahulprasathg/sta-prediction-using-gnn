"""Controlled CPU pilot: original MSE objective versus endpoint MAE."""
import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import numpy as np
import pandas as pd
import torch
from gnn_data import load_graphs, fit_preprocessing, tensorize
from gnn_model import EndpointGraphSAGE

parser = argparse.ArgumentParser()
parser.add_argument('--epochs', type=int, default=200)
parser.add_argument('--design', default='ethmac')
parser.add_argument('--tag', required=True)
parser.add_argument('--objectives', nargs='+', choices=['mse','mae','standardized_mse'], default=['mse','mae'])
args = parser.parse_args()
out = ROOT / 'results/gnn_cpu_pilot' / args.tag
out.mkdir(parents=True, exist_ok=False)
torch.set_num_threads(4)
graphs = load_graphs()
names = sorted(set(graphs) - {args.design})
prep = fit_preprocessing(graphs, names)
batches = [tensorize(graphs[n], prep) for n in names]
count = sum(len(b['target_residual']) for b in batches)
architecture = dict(input_dim=batches[0]['inputs']['x'].shape[1], hidden_dim=64, num_layers=3, constraint_dim=3)
protocol = dict(test_design=args.design, seed=42, epochs=args.epochs, learning_rate=.001,
                objectives=args.objectives, weighting='equal endpoints', architecture=architecture,
                selection='Fixed pilot; no held-out early stopping or tuning. Exploratory, not a generalization claim.')
(out/'protocol.json').write_text(json.dumps(protocol, indent=2))
reports = []
for objective in args.objectives:
    targets = torch.cat([b['target_residual'] for b in batches])
    center = targets.mean().item() if objective == 'standardized_mse' else 0.
    scale = targets.std(unbiased=False).item() if objective == 'standardized_mse' else 1.
    assert scale > 0
    torch.manual_seed(42)
    model = EndpointGraphSAGE(**architecture)
    optimizer = torch.optim.Adam(model.parameters(), lr=.001)
    history = []
    start = perf_counter()
    for epoch in range(1, args.epochs+1):
        optimizer.zero_grad(set_to_none=True)
        loss_sum = 0.
        for batch in batches:
            error = model(**batch['inputs']) - (batch['target_residual']-center)/scale
            loss = (error.abs() if objective == 'mae' else error.square()).sum()/count
            assert torch.isfinite(loss)
            loss.backward()
            loss_sum += loss.item()
        assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
        optimizer.step()
        history.append(dict(epoch=epoch, loss=loss_sum))
        if epoch == 1 or epoch % 20 == 0:
            print(f'{objective} epoch={epoch} loss={loss_sum:.6f} elapsed={perf_counter()-start:.1f}s', flush=True)
    seconds = perf_counter()-start
    test = tensorize(graphs[args.design], prep)
    model.eval()
    with torch.inference_mode():
        residual = model(**test['inputs']).numpy()*scale+center
    predicted = test['clock_period_ns']-residual
    error = predicted-test['slack_ns']
    report = dict(objective=objective, epochs=args.epochs, fit_seconds=seconds,
                  mae_ns=float(np.abs(error).mean()), rmse_ns=float(np.sqrt((error**2).mean())),
                  within_100ps_percent=float(100*(np.abs(error)<=.1).mean()))
    torch.save(dict(architecture=architecture, state_dict=model.state_dict(), target_center=center, target_scale=scale), out/f'{objective}.pt')
    pd.DataFrame(history).to_csv(out/f'{objective}_history.csv', index=False)
    pd.DataFrame(dict(node=test['endpoint_names'], slack_ns=test['slack_ns'], predicted_slack_ns=predicted)).to_csv(out/f'{objective}_predictions.csv', index=False)
    reports.append(report)
    (out/'results.json').write_text(json.dumps(reports, indent=2))
    print(report, flush=True)
print(out)
