"""Resumable CPU evaluation of a fixed training-only target standardization recipe."""
import argparse
import math
import hashlib
import json
import platform
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import torch
from gnn_output_offset_data import EXPECTED_SHA, fit_preprocessing, load_graphs, tensorize
from gnn_skip_model import EndpointGraphSAGE

ROOT = Path(__file__).resolve().parents[1]


def learning_rate(epoch):
    """Fixed schedule; independent of held-out data and resume state."""
    if not 1 <= epoch <= 200:
        raise ValueError('Schedule requires epochs 1 through 200')
    if epoch <= 100:
        return .001
    return .0001 + .0009 * (1 + math.cos(math.pi * (epoch - 100) / 100)) / 2


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def score(actual, predicted):
    error = np.asarray(predicted)-np.asarray(actual)
    assert np.isfinite(error).all()
    return dict(endpoints=len(error), mae_ns=float(np.abs(error).mean()),
                rmse_ns=float(np.sqrt(np.mean(error**2))),
                within_100ps_percent=float(100*np.mean(np.abs(error)<=.1)),
                signed_error_ns=float(error.mean()))


def verify_complete(folder, config):
    if not (folder/'metrics.json').exists():
        return False
    report = json.loads((folder/'metrics.json').read_text())
    if report['config'] != config:
        raise ValueError(f'Existing configuration differs: {folder}')
    for name, expected in report['artifact_hashes'].items():
        if digest(folder/name) != expected:
            raise ValueError(f'Artifact changed: {folder/name}')
    return True


def train_fold(graphs, design, seed, args, output):
    folder = output/f'seed_{seed}'/design
    folder.mkdir(parents=True, exist_ok=True)
    names = sorted(set(graphs)-{design})
    config = dict(design=design, seed=seed, epochs=args.epochs, threads=args.threads,
                  train_designs=names, dataset_sha256=EXPECTED_SHA,
                  source_hashes={n:digest(ROOT/'scripts'/n) for n in
                                 ('gnn_data.py','gnn_path_data.py','gnn_output_offset_data.py','gnn_model.py','gnn_skip_model.py','train_gnn_l1_mixed.py')})
    if verify_complete(folder, config):
        print(f'SKIP verified {seed}/{design}', flush=True)
        return
    prep = fit_preprocessing(graphs, names)
    batches = [tensorize(graphs[n], prep) for n in names]
    targets = torch.cat([b['target_residual'] for b in batches])
    center, scale = targets.mean().item(), targets.std(unbiased=False).item()
    assert np.isfinite([center,scale]).all() and scale > 0
    architecture = dict(input_dim=batches[0]['inputs']['x'].shape[1], constraint_dim=5,
                        hidden_dim=64, num_layers=3)
    torch.manual_seed(seed)
    model = EndpointGraphSAGE(**architecture)
    optimizer = torch.optim.Adam(model.parameters(), lr=.001)
    history, elapsed, first_epoch = [], 0., 1
    recovery = folder/'resume.pt'
    if recovery.exists():
        checkpoint = torch.load(recovery, map_location='cpu', weights_only=True)
        if checkpoint['config'] != config:
            raise ValueError(f'Resume configuration differs: {folder}')
        model.load_state_dict(checkpoint['state_dict'])
        optimizer.load_state_dict(checkpoint['optimizer'])
        history, elapsed = checkpoint['history'], checkpoint['fit_seconds']
        first_epoch = checkpoint['epoch']+1
        torch.set_rng_state(checkpoint['rng_state'])
    start = perf_counter()
    for epoch in range(first_epoch, args.epochs+1):
        for group in optimizer.param_groups:
            group['lr'] = learning_rate(epoch)
        model.train()
        optimizer.zero_grad(set_to_none=True)
        total = 0.
        for batch in batches:
            error = model(**batch['inputs'])-(batch['target_residual']-center)/scale
            loss = (error.abs() + .1 * error.square()).sum()/len(targets)
            if not torch.isfinite(loss):
                raise ValueError(f'Nonfinite loss: {design}/{seed}/{epoch}')
            loss.backward()
            total += loss.item()
        if not all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()):
            raise ValueError('Nonfinite or missing gradient')
        optimizer.step()
        history.append(dict(epoch=epoch, standardized_train_mixed_loss=total, learning_rate=learning_rate(epoch)))
        if epoch % 20 == 0 or epoch == args.epochs:
            checkpoint = dict(config=config, epoch=epoch, history=history,
                              state_dict=model.state_dict(), optimizer=optimizer.state_dict(),
                              rng_state=torch.get_rng_state(), fit_seconds=elapsed+perf_counter()-start)
            temporary = folder/'resume.tmp'
            torch.save(checkpoint, temporary)
            temporary.replace(recovery)
            print(f'TRAIN {seed}/{design} epoch={epoch}/{args.epochs} loss={total:.6f}', flush=True)
    fit_seconds = elapsed+perf_counter()-start
    # Held-out labels are used only after the fixed training schedule ends.
    test = tensorize(graphs[design], prep)
    model.eval()
    with torch.inference_mode():
        predicted = test['slack_reference_ns']-(model(**test['inputs']).numpy()*scale+center)
    joblib.dump(prep, folder/'preprocessing.joblib')
    torch.save(dict(architecture=architecture, state_dict=model.state_dict(),
                    target_center=center, target_scale=scale), folder/'model.pt')
    saved = torch.load(folder/'model.pt', map_location='cpu', weights_only=True)
    restored = EndpointGraphSAGE(**saved['architecture'])
    restored.load_state_dict(saved['state_dict'])
    restored.eval()
    restored_test = tensorize(graphs[design], joblib.load(folder/'preprocessing.joblib'))
    with torch.inference_mode():
        replay = restored_test['slack_reference_ns']-(restored(**restored_test['inputs']).numpy()*saved['target_scale']+saved['target_center'])
    np.testing.assert_allclose(predicted, replay, rtol=1e-6, atol=1e-6)
    pd.DataFrame(dict(design=design,node=test['endpoint_names'],slack_ns=test['slack_ns'],
                      predicted_slack_ns=predicted)).to_csv(folder/'predictions.csv',index=False)
    pd.DataFrame(history).to_csv(folder/'training_history.csv',index=False)
    report = dict(config=config, target_center=center,target_scale=scale,fit_seconds=fit_seconds,
                  metrics=score(test['slack_ns'],predicted),saved_prediction_check='passed',
                  artifact_hashes={n:digest(folder/n) for n in
                                   ('model.pt','preprocessing.joblib','predictions.csv','training_history.csv')})
    write_json(folder/'metrics.json',report)
    print(f'COMPLETE {seed}/{design} {report["metrics"]}',flush=True)


def summarize(output, designs, seeds):
    rows, aggregates = [], []
    for seed in seeds:
        errors = {name:[] for name in ('l1_mixed_gnn','path_gnn','skip_gnn','standardized_gnn','original_gnn','xgboost')}
        folds = {name:[] for name in errors}
        for design in designs:
            folder = output/f'seed_{seed}'/design
            if not (folder/'metrics.json').exists():
                continue
            candidate = pd.read_csv(folder/'predictions.csv').set_index(['design','node'])
            paths = dict(l1_mixed_gnn=folder/'predictions.csv',
                         path_gnn=ROOT/'results/gnn_path_v1'/f'seed_{seed}'/design/'predictions.csv',
                         skip_gnn=ROOT/'results/gnn_skip_v1'/f'seed_{seed}'/design/'predictions.csv',
                         standardized_gnn=ROOT/'results/gnn_standardized_v1'/f'seed_{seed}'/design/'predictions.csv',
                         original_gnn=ROOT/'results/gnn_repaired_v1'/f'seed_{seed}'/design/'predictions.csv',
                         xgboost=ROOT/'results/xgboost_residual_v1'/design/'predictions.csv')
            for name,path in paths.items():
                data = pd.read_csv(path).set_index(['design','node'])
                assert data.index.is_unique and set(data.index)==set(candidate.index)
                data = data.loc[candidate.index]
                np.testing.assert_allclose(data.slack_ns,candidate.slack_ns,rtol=0,atol=1e-9)
                metrics = score(data.slack_ns,data.predicted_slack_ns)
                rows.append(dict(seed=seed,design=design,model=name,**metrics))
                errors[name].extend((data.predicted_slack_ns-data.slack_ns).tolist())
                folds[name].append(metrics['mae_ns'])
        for name in errors:
            if errors[name]:
                aggregates.append(dict(seed=seed,model=name,completed_designs=len(folds[name]),
                                       macro_mae_ns=float(np.mean(folds[name])),
                                       **score(np.zeros(len(errors[name])),errors[name])))
    pd.DataFrame(rows).to_csv(output/'fold_comparison.csv',index=False)
    pd.DataFrame(aggregates).to_csv(output/'aggregate_comparison.csv',index=False)
    write_json(output/'status.json',dict(completed_runs=len(rows)//6,planned_runs=len(designs)*len(seeds),
               complete=len(rows)//6==len(designs)*len(seeds),
               scope='Exploratory. Partial aggregates cover completed folds only. XGBoost repeats across seeds are not independent runs.'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--epochs',type=int,default=200)
    parser.add_argument('--threads',type=int,default=4)
    parser.add_argument('--designs',nargs='+')
    parser.add_argument('--seeds',nargs='+',type=int,default=[42,43,44])
    parser.add_argument('--output',type=Path,default=ROOT/'results/gnn_l1_mixed_v1')
    args = parser.parse_args()
    if not 1 <= args.epochs <= 200 or args.threads<1:
        raise ValueError('Epochs and threads must be positive')
    torch.set_num_threads(args.threads)
    graphs = load_graphs()
    designs = sorted(args.designs or graphs)
    if len(designs)!=len(set(designs)) or not set(designs)<=set(graphs) or len(args.seeds)!=len(set(args.seeds)):
        raise ValueError('Invalid design or seed list')
    args.output.mkdir(parents=True,exist_ok=True)
    protocol = dict(designs=designs,seeds=args.seeds,epochs=args.epochs,threads=args.threads,
                    objective='known output-delay subtraction, training-only target standardization, endpoint-weighted (MAE + 0.1*MSE), endpoint feature skip and two training-scaled register-bounded path proxies',
                    optimizer='Adam lr=0.001 epochs1-100 then cosine decay to0.0001 at epoch200',architecture='3-layer GraphSAGE, width 64, concatenated initial endpoint embedding plus two path proxies',
                    dataset_sha256=EXPECTED_SHA,device='cpu',torch=torch.__version__,python=platform.python_version(),
                    selection='Fixed recipe across all folds/seeds; no held-out early stopping; exploratory.')
    if (args.output/'protocol.json').exists() and json.loads((args.output/'protocol.json').read_text())!=protocol:
        raise ValueError('Output protocol differs; choose a new output directory')
    write_json(args.output/'protocol.json',protocol)
    summarize(args.output,designs,args.seeds)
    for seed in args.seeds:
        for design in designs:
            train_fold(graphs,design,seed,args,args.output)
            summarize(args.output,designs,args.seeds)


if __name__=='__main__':
    main()





