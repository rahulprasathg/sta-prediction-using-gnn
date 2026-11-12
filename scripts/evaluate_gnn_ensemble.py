"""Evaluate a fixed equal-weight ensemble; no weights fitted to holdout labels."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def score(actual, predicted):
    error = np.asarray(predicted)-np.asarray(actual)
    return dict(mae_ns=float(np.abs(error).mean()),
                rmse_ns=float(np.sqrt(np.mean(error**2))),
                within_100ps_percent=float(100*np.mean(np.abs(error)<=.1)))


def main():
    source=ROOT/'results/gnn_standardized_v1'
    output=ROOT/'results/gnn_equal_ensemble_v1'
    output.mkdir(exist_ok=False)
    protocol=json.loads((source/'protocol.json').read_text())
    seeds=[42,43,44]
    assert protocol['seeds']==seeds
    assert json.loads((source/'status.json').read_text())['complete']
    (output/'protocol.json').write_text(json.dumps(dict(seeds=seeds,weights=[1/3]*3,
        rationale='Reduce seed variability by averaging all seeds; fixed equal weights before evaluation.',
        scope='Exploratory previously inspected holdouts; ensemble of three GNNs, not a single model.'),indent=2))
    all_rows=[]
    summaries=[]
    for design in protocol['designs']:
        frames=[]
        for seed in seeds:
            folder=source/f'seed_{seed}'/design
            report=json.loads((folder/'metrics.json').read_text())
            assert design not in report['config']['train_designs']
            path=folder/'predictions.csv'
            assert hashlib.sha256(path.read_bytes()).hexdigest()==report['artifact_hashes']['predictions.csv']
            frame=pd.read_csv(path).set_index(['design','node']).sort_index()
            assert frame.index.is_unique
            frames.append(frame)
        for frame in frames[1:]:
            assert frame.index.equals(frames[0].index)
            np.testing.assert_allclose(frame.slack_ns,frames[0].slack_ns,rtol=0,atol=1e-9)
        predictions=np.stack([f.predicted_slack_ns.to_numpy() for f in frames])
        result=frames[0][['slack_ns']].copy()
        result['predicted_slack_ns']=predictions.mean(axis=0)
        result['seed_prediction_std_ns']=predictions.std(axis=0,ddof=1)
        result.reset_index().to_csv(output/f'{design}_predictions.csv',index=False)
        all_rows.append(result)
        summaries.append(dict(design=design,endpoints=len(result),**score(result.slack_ns,result.predicted_slack_ns)))
    pd.DataFrame(summaries).to_csv(output/'fold_metrics.csv',index=False)
    pooled=pd.concat(all_rows)
    summary=dict(designs=len(summaries),endpoints=len(pooled),
        macro_mae_ns=float(np.mean([r['mae_ns'] for r in summaries])),
        **score(pooled.slack_ns,pooled.predicted_slack_ns),
        caveat='Three-model ensemble requires three model evaluations; latency not benchmarked.')
    (output/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
