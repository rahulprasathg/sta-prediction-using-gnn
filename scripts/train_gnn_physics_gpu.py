"""Physics-assisted GraphSAGE correction, fixed 39-run whole-design evaluation."""
import argparse
import math
import hashlib
import json
import platform
from pathlib import Path
from time import perf_counter
from gpu_runtime import move, sync, environment, rng_save, rng_restore, cpu_tree

import joblib
import numpy as np
import pandas as pd
import torch
from gnn_physics_data import FEATURE_SHA, EXPECTED_SHA, fit_preprocessing, load_graphs, tensorize
from gnn_head_dropout_model import EndpointGraphSAGE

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
    config = dict(device=args.device, precision="float32", tf32=False, deterministic_algorithms=False, source_commit=args.source_commit, environment=args.environment, design=design, seed=seed, epochs=args.epochs, threads=args.threads,
                  train_designs=names, dataset_sha256=EXPECTED_SHA,physical_feature_sha256=FEATURE_SHA,dataset_manifest_sha256=digest(ROOT/"data/gnn_repaired_v1/manifest.json"),
                  source_hashes={n:digest(ROOT/'scripts'/n) for n in
                                 ('gnn_data.py','gnn_path_data.py','gnn_output_offset_data.py','gnn_model.py','gnn_skip_model.py','gnn_leaky_model.py','train_gnn_l1_leaky.py','train_gnn_l1_leaky_gpu.py','train_gnn_head_dropout_gpu.py','train_gnn_physics_gpu.py','gnn_physics_data.py','gnn_head_dropout_model.py','gpu_runtime.py')})
    if verify_complete(folder, config):
        print(f'SKIP verified {seed}/{design}', flush=True)
        return
    prep = fit_preprocessing(graphs, names)
    batches = [tensorize(graphs[n], prep) for n in names]
    targets = torch.cat([b['target_residual'] for b in batches])
    center, scale = targets.mean().item(), targets.std(unbiased=False).item()
    assert np.isfinite([center,scale]).all() and scale > 0
    architecture = dict(input_dim=batches[0]['inputs']['x'].shape[1], constraint_dim=13,
                        hidden_dim=64, num_layers=3)
    batches = [move(b, args.device) for b in batches]
    __import__("random").seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    model = EndpointGraphSAGE(**architecture).to(args.device)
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
        rng_restore(checkpoint['rng_state'])
    sync(args.device)
    if args.device == "cuda": torch.cuda.reset_peak_memory_stats()
    start = perf_counter()
    for epoch in range(first_epoch, args.epochs+1):
        for group in optimizer.param_groups:
            group['lr'] = learning_rate(epoch)
        model.train()
        optimizer.zero_grad(set_to_none=True)
        total = 0.
        for batch in batches:
            error = model(**batch['inputs'])-(batch['target_residual']-center)/scale
            loss = error.abs().sum()/len(targets)
            if not torch.isfinite(loss):
                raise ValueError(f'Nonfinite loss: {design}/{seed}/{epoch}')
            loss.backward()
            total += loss.item()
        if not all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()):
            raise ValueError('Nonfinite or missing gradient')
        optimizer.step()
        history.append(dict(epoch=epoch, standardized_train_mae=total, learning_rate=learning_rate(epoch)))
        sync(args.device)
        if epoch % 20 == 0 or epoch == args.epochs:
            checkpoint = dict(config=config, epoch=epoch, history=history,
                              state_dict=cpu_tree(model.state_dict()), optimizer=cpu_tree(optimizer.state_dict()),
                              rng_state=rng_save(), fit_seconds=elapsed+perf_counter()-start)
            temporary = folder/'resume.tmp'
            torch.save(checkpoint, temporary)
            temporary.replace(recovery)
            print(f'TRAIN {seed}/{design} epoch={epoch}/{args.epochs} loss={total:.6f}', flush=True)
    sync(args.device)
    fit_seconds = elapsed+perf_counter()-start
    peak_vram_bytes = torch.cuda.max_memory_allocated() if args.device == "cuda" else 0
    peak_reserved_vram_bytes = torch.cuda.max_memory_reserved() if args.device == "cuda" else 0
    # Held-out labels are used only after the fixed training schedule ends.
    test = tensorize(graphs[design], prep)
    model.eval()
    with torch.inference_mode():
        predicted = test['slack_reference_ns']-(model(**move(test['inputs'], args.device)).cpu().numpy()*scale+center)
    joblib.dump(prep, folder/'preprocessing.joblib')
    torch.save(dict(architecture=architecture, state_dict=cpu_tree(model.state_dict()),
                    target_center=center, target_scale=scale), folder/'model.pt')
    saved = torch.load(folder/'model.pt', map_location='cpu', weights_only=True)
    restored = EndpointGraphSAGE(**saved['architecture'])
    restored.load_state_dict(saved['state_dict'])
    restored.eval()
    restored_gpu = EndpointGraphSAGE(**saved["architecture"]).to(args.device)
    restored_gpu.load_state_dict(saved["state_dict"])
    restored_gpu.eval()
    with torch.inference_mode():
        same_device = test["slack_reference_ns"]-(restored_gpu(**move(test["inputs"],args.device)).cpu().numpy()*saved["target_scale"]+saved["target_center"])
    np.testing.assert_allclose(predicted,same_device,rtol=1e-5,atol=1e-5)
    restored_test = tensorize(graphs[design], joblib.load(folder/'preprocessing.joblib'))
    with torch.inference_mode():
        replay = restored_test['slack_reference_ns']-(restored(**restored_test['inputs']).numpy()*saved['target_scale']+saved['target_center'])
    np.testing.assert_allclose(predicted, replay, rtol=1e-5, atol=1e-5)
    pd.DataFrame(dict(design=design,node=test['endpoint_names'],slack_ns=test['slack_ns'],
                      predicted_slack_ns=predicted)).to_csv(folder/'predictions.csv',index=False)
    pd.DataFrame(history).to_csv(folder/'training_history.csv',index=False)
    report = dict(peak_reserved_vram_bytes=peak_reserved_vram_bytes,peak_vram_bytes=peak_vram_bytes, config=config, target_center=center,target_scale=scale,fit_seconds=fit_seconds,
                  metrics=score(test['slack_ns'],predicted),saved_prediction_check='same-device and CPU replay rtol=1e-5 atol=1e-5 ns passed',same_device_replay_max_abs_ns=float(np.max(np.abs(predicted-same_device))),cpu_replay_max_abs_ns=float(np.max(np.abs(predicted-replay))),
                  artifact_hashes={n:digest(folder/n) for n in
                                   ('model.pt','preprocessing.joblib','predictions.csv','training_history.csv')})
    write_json(folder/'metrics.json',report)
    print(f'COMPLETE {seed}/{design} {report["metrics"]}',flush=True)


def main():
    from gpu_runtime import configure, exclusive_job
    parser=argparse.ArgumentParser()
    parser.add_argument('--device',choices=['cpu','cuda'],default='cuda')
    parser.add_argument('--epochs',type=int,default=200)
    parser.add_argument('--threads',type=int,default=4)
    parser.add_argument('--designs',nargs='+')
    parser.add_argument('--seeds',nargs='+',type=int,default=[42,43,44])
    parser.add_argument('--source-commit',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not __import__("re").fullmatch("[0-9a-f]{40}",args.source_commit): raise ValueError("Require an exact 40-character published source commit")
    if args.epochs!=200 or args.seeds!=[42,43,44] or args.designs:
        raise ValueError('Controlled baseline requires all designs, seeds 42/43/44 and 200 epochs')
    configure(args.threads)
    if args.device=='cuda' and not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable; refusing CPU fallback')
    args.environment=environment()
    with exclusive_job():
        graphs=load_graphs(); designs=sorted(graphs)
        if len(designs)!=13: raise ValueError('Expected 13 holdouts')
        args.output.mkdir(parents=True,exist_ok=True)
        protocol=dict(designs=designs,seeds=args.seeds,epochs=args.epochs,threads=args.threads,device=args.device,source_commit=args.source_commit,environment=args.environment,dataset_sha256=EXPECTED_SHA,dataset_manifest_sha256=digest(ROOT/'data/gnn_repaired_v1/manifest.json'),
            physical_feature_sha256=FEATURE_SHA, objective='Head-dropout GraphSAGE plus eight pin-timing features; learn clock - physical_residual - slack; full graph; no workers; fixed final epoch; tolerance 0.1 ns')
        path=args.output/'protocol.json'
        if path.exists() and json.loads(path.read_text())!=protocol: raise ValueError('Protocol differs')
        write_json(path,protocol)
        for seed in args.seeds:
            for design in designs:
                train_fold(graphs,design,seed,args,args.output)
                complete=sum(1 for p in args.output.glob('seed_*/*/metrics.json'))
                write_json(args.output/'status.json',dict(completed_runs=complete,planned_runs=39,complete=complete==39,independently_verified=False))

if __name__=='__main__': main()
