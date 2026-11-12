"""Compare fixed CPU boosted readouts with and without frozen GraphSAGE features."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
from xgboost import XGBRegressor
from gnn_data import load_graphs, tensorize
from gnn_skip_model import EndpointGraphSAGE
from train_gnn_standardized import score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/gnn_boosted_readout_v1'


def main():
    OUT.mkdir(exist_ok=False)
    graphs = load_graphs()
    torch.set_num_threads(4)
    summary = []
    params = dict(n_estimators=300, max_depth=4, learning_rate=.05, tree_method='hist',
                  random_state=42, n_jobs=4, objective='reg:squarederror')
    (OUT/'protocol.json').write_text(json.dumps(dict(params=params, seeds=[42,43,44],
        features='Encoded endpoint features and constraints; hybrid also uses the frozen GNN penultimate layer.',
        split='Same 13 whole-design holdouts; no held-out labels for fitting or selection.'), indent=2))
    for test in sorted(graphs):
        train = sorted(set(graphs)-{test})
        base = ROOT/'results/gnn_skip_v1'
        prep = joblib.load(base/'seed_42'/test/'preprocessing.joblib')
        assert sorted(prep['train_designs']) == train
        batches = [tensorize(graphs[n], prep) for n in train+[test]]
        direct = [torch.cat([b['inputs']['x'][b['inputs']['endpoint_indices']],
                             b['inputs']['endpoint_constraints']],dim=1).numpy() for b in batches]
        targets = np.concatenate([b['target_residual'].numpy() for b in batches[:-1]])
        held = batches[-1]
        frame = pd.DataFrame(dict(design=test,node=held['endpoint_names'],slack_ns=held['slack_ns']))
        def fit(features, name):
            tree = XGBRegressor(**params)
            tree.fit(np.concatenate(features[:-1]),targets)
            frame[name] = held['clock_period_ns']-tree.predict(features[-1])
            tree.save_model(OUT/f'{test}_{name}.ubj')
        fit(direct,'endpoint_only')
        for seed in (42,43,44):
            folder = base/f'seed_{seed}'/test
            config = json.loads((folder/'metrics.json').read_text())['config']
            assert sorted(config['train_designs']) == train
            assert (folder/'preprocessing.joblib').read_bytes() == (base/'seed_42'/test/'preprocessing.joblib').read_bytes()
            ck = torch.load(folder/'model.pt',map_location='cpu',weights_only=True)
            model = EndpointGraphSAGE(**ck['architecture'])
            model.load_state_dict(ck['state_dict'])
            model.eval()
            hidden = []
            hook = model.head[-1].register_forward_pre_hook(lambda module, inputs: hidden.append(inputs[0].numpy()))
            with torch.inference_mode():
                for b in batches:
                    model(**b['inputs'])
            hook.remove()
            fit([np.column_stack(pair) for pair in zip(direct,hidden)], f'hybrid_{seed}')
        frame.to_csv(OUT/f'{test}_predictions.csv',index=False)
        for name in frame.columns[3:]:
            summary.append(dict(design=test,model=name,**score(frame.slack_ns,frame[name])))
        print(test,flush=True)
    folds=pd.DataFrame(summary)
    folds.to_csv(OUT/'fold_metrics.csv',index=False)
    pooled=pd.concat([pd.read_csv(OUT/f'{n}_predictions.csv') for n in sorted(graphs)])
    assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    scores=[dict(model=name,macro_mae_ns=folds.loc[folds.model==name,'mae_ns'].mean(),
                 **score(pooled.slack_ns,pooled[name])) for name in pooled.columns[3:]]
    (OUT/'results.json').write_text(json.dumps(scores,indent=2))
    print(json.dumps(scores,indent=2))
if __name__=='__main__':
    main()
