"""Fixed I/O-budget-centred branch; preserve baseline on register-only endpoints."""
import json
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_oof_correction import ROOT,CONTROL,BASE,features,predict,load_graphs,path_baseline,score,digest

def main():
    out=ROOT/'results/xgboost_io_budget_branch_v1';out.mkdir(exist_ok=False)
    assert torch.cuda.is_available();torch.set_num_threads(4)
    graph=load_graphs();names=sorted(graph);paths={n:path_baseline(g) for n,g in graph.items()}
    fpath=ROOT/'results/xgboost_io_budget_audit_v1/label_free_features.csv'
    flags=pd.read_csv(fpath).set_index(['design','node']);assert flags.index.is_unique
    batches={}
    for n,g in graph.items():
        ids=[g['node_ids'][i] for i in g['endpoint_indices']];f=flags.loc[[(n,i) for i in ids]]
        raw=np.asarray(g['endpoint_constraints'],dtype=float);schema=g['constraint_names']
        pi=f.input_reachable.to_numpy(dtype=bool);reg=f.register_reachable.to_numpy(dtype=bool)
        od=raw[:,schema.index('endpoint_output_delay_ns')];inp=raw[:,schema.index('configured_input_delay_ns')]
        clock=raw[:,schema.index('clock_period_ns')];y=np.asarray(g['target_slack_ns'])
        batches[n]=dict(ids=ids,flags=np.column_stack([pi,reg]).astype(np.float32),eligible=pi|(od>0),offset=pi*inp+od,clock=clock,slack=y)
    hashes={n:digest(CONTROL/n/'baseline.ubj') for n in names}
    protocol=dict(params=BASE,features_sha256=digest(fpath),source_sha256=digest(__file__),base_hashes=hashes,
        branch='Only endpoints with clock-compatible input reachability OR a nonzero output budget. Others retain frozen baseline exactly.',
        target='clock_period - slack - output_delay - input_reachable*configured_input_delay',
        mixed_paths='Budget centering is an algebraic reference. Remaining target may be negative; do not interpret as true physical delay or clip it. No STA launch type is an input.',
        settings='One fixed 13-fold comparison; no tuning or early stopping. Original training-only preprocessing; branch uses eligible training endpoints with equal weight.',
        scope='Exploratory previously inspected designs, not new-circuit evidence. No labels/report columns in reachability inputs.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    tables=[];rows=[]
    for held in names:
        train=sorted(set(names)-{held});prep=joblib.load(CONTROL/held/'preprocessing.joblib');assert prep['train_designs']==train
        xs={n:np.column_stack([features(graph[n],prep,paths[n]),batches[n]['flags']]) for n in names}
        X=np.concatenate([xs[n][batches[n]['eligible']] for n in train])
        y=np.concatenate([(batches[n]['clock']-batches[n]['slack']-batches[n]['offset'])[batches[n]['eligible']] for n in train]).astype(np.float32)
        assert len(y)>0 and np.isfinite(X).all() and np.isfinite(y).all()
        model=xgb.XGBRegressor(**BASE);model.fit(X,y);booster=model.get_booster()
        assert json.loads(booster.save_config())['learner']['generic_param']['device'].startswith('cuda')
        folder=out/held;folder.mkdir();model.save_model(folder/'io_model.ubj');joblib.dump(prep,folder/'preprocessing.joblib')
        b=batches[held];saved=pd.read_csv(CONTROL/held/'predictions.csv').set_index('node').loc[b['ids']]
        np.testing.assert_allclose(saved.slack_ns,b['slack'],rtol=0,atol=1e-9)
        base=saved.baseline.to_numpy();candidate=base.copy();mask=b['eligible'];dm=xgb.DMatrix(xs[held][mask],nthread=4)
        p=booster.predict(dm);replay=xgb.Booster();replay.load_model(folder/'io_model.ubj');replay.set_param({'device':'cuda:0','nthread':4})
        np.testing.assert_array_equal(p,replay.predict(dm))
        candidate[mask]=b['clock'][mask]-b['offset'][mask]-p
        np.testing.assert_array_equal(candidate[~mask],base[~mask])
        f=pd.DataFrame(dict(design=held,node=b['ids'],slack_ns=b['slack'],baseline=base,budget_branch=candidate,uses_io_branch=mask))
        f.to_csv(folder/'predictions.csv',index=False);tables.append(f)
        m={k:score(f.slack_ns,f[k]) for k in ['baseline','budget_branch']};rows.extend(dict(design=held,model=k,**v) for k,v in m.items())
        (folder/'metrics.json').write_text(json.dumps(m,indent=2));print(held,json.dumps(m),flush=True)
    pooled=pd.concat(tables,ignore_index=True);assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    summary={k:score(pooled.slack_ns,pooled[k]) for k in ['baseline','budget_branch']}
    summary['gain_pp']=summary['budget_branch']['within_100ps_pct']-summary['baseline']['within_100ps_pct']
    h0=(pooled.baseline-pooled.slack_ns).abs()<=.1;h1=(pooled.budget_branch-pooled.slack_ns).abs()<=.1
    summary['paired_hits']={'gained':int((~h0&h1).sum()),'lost':int((h0&~h1).sum())}
    summary['unchanged_endpoints']=int((~pooled.uses_io_branch).sum())
    assert all(digest(CONTROL/n/'baseline.ubj')==hashes[n] for n in names)
    summary['original_checkpoints_unchanged']=True
    pd.DataFrame(rows).to_csv(out/'fold_metrics.csv',index=False);(out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
