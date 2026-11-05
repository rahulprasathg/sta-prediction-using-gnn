"""Fixed full holdout evaluation after the physical-feature pilot passed its gate."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_pinload_experiment import ROOT, digest, load_graphs, fit_preprocessing, tensorize, path_baseline, score, EXPECTED_SHA
from xgboost_physical_features import prepare

def main():
    pilot=ROOT/'results/xgboost_physical_pilot_v3'
    assert json.loads((pilot/'summary.json').read_text())['gate_passed']
    out=ROOT/'results/xgboost_physical_full_v1';out.mkdir(exist_ok=False)
    assert torch.cuda.is_available();torch.set_num_threads(4)
    graphs=load_graphs();physical,provenance=prepare(graphs)
    paths={n:path_baseline(g) for n,g in graphs.items()}
    params=dict(n_estimators=300,max_depth=4,learning_rate=.05,tree_method='hist',device='cuda:0',n_jobs=4,random_state=42,objective='reg:squarederror')
    protocol=dict(params=params,dataset_sha256=EXPECTED_SHA,physical=provenance,pilot_summary_sha256=digest(pilot/'summary.json'),
        source_sha256=digest(Path(__file__)),scope='Exploratory previously inspected holdouts, now requiring physical SPEF inputs; no unseen-circuit accuracy claim.',
        selection='One fixed physical candidate after prespecified pilot gate; no test-label model selection, no early stopping; equal endpoint weight.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    frames=[];rows=[]
    for design in sorted(graphs):
        train=sorted(set(graphs)-{design});prep=fit_preprocessing({n:graphs[n] for n in train},train)
        order=train+[design];batches={n:tensorize(graphs[n],prep) for n in order}
        arrays={n:np.column_stack([b['inputs']['x'][b['inputs']['endpoint_indices']].numpy(),b['inputs']['endpoint_constraints'].numpy(),paths[n],physical[n]]) for n,b in batches.items()}
        folder=out/design;folder.mkdir();joblib.dump(prep,folder/'preprocessing.joblib')
        model=xgb.XGBRegressor(**params)
        model.fit(np.concatenate([arrays[n] for n in train]),np.concatenate([batches[n]['target_residual'].numpy() for n in train]))
        assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
        dm=xgb.DMatrix(arrays[design],nthread=4);pred=model.get_booster().predict(dm)
        model.save_model(folder/'model.ubj');replay=xgb.Booster();replay.load_model(folder/'model.ubj');replay.set_param({'device':'cuda:0'})
        np.testing.assert_allclose(pred,replay.predict(dm),rtol=1e-6,atol=1e-6)
        b=batches[design];f=pd.DataFrame(dict(design=design,node=b['endpoint_names'],slack_ns=b['slack_ns'],physical=b['clock_period_ns']-pred))
        saved=pd.read_csv(ROOT/'results/xgboost_pinload_v1'/design/'predictions.csv')
        assert len(saved)==len(f) and not saved.node.duplicated().any()
        f=f.merge(saved[['design','node','slack_ns','baseline']],on=['design','node'],validate='one_to_one',suffixes=('','_control'))
        assert len(f)==len(saved);np.testing.assert_allclose(f.slack_ns,f.slack_ns_control,atol=1e-9,rtol=0)
        f.drop(columns='slack_ns_control').to_csv(folder/'predictions.csv',index=False);frames.append(f)
        metrics={m:score(f.slack_ns,f[m]) for m in ['baseline','physical']}
        (folder/'metrics.json').write_text(json.dumps(metrics,indent=2))
        rows.extend([dict(design=design,model=m,**metrics[m]) for m in metrics])
        print(design,json.dumps(metrics),flush=True)
    pooled=pd.concat(frames,ignore_index=True)
    assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    summary={m:score(pooled.slack_ns,pooled[m]) for m in ['baseline','physical']}
    summary['accuracy_gain_pp']=summary['physical']['within_100ps_pct']-summary['baseline']['within_100ps_pct']
    summary['ninety_percent_achieved']=summary['physical']['within_100ps_pct']>=90
    summary['checks']='All 13 GPU checkpoints replayed; label and endpoint alignment passed. Original controls unchanged.'
    (out/'summary.json').write_text(json.dumps(summary,indent=2));pd.DataFrame(rows).to_csv(out/'fold_metrics.csv',index=False)
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
