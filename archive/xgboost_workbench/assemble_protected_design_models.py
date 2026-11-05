"""Explicit retrospective named-design configuration; not a learned selector."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from xgboost_oof_correction import ROOT,CONTROL,features,predict,load_graphs,path_baseline,score,digest

def main():
    physical=ROOT/'results/xgboost_physical_full_v1'
    out=ROOT/'results/xgboost_protected_designs_v1';out.mkdir(exist_ok=False)
    graphs=load_graphs();names=sorted(graphs);selected={};frames=[];folds=[]
    protected={n:{f:digest(physical/n/f) for f in ['model.ubj','preprocessing.joblib','predictions.csv']} for n in ['gcd','fifo']}
    truth=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv')
    for n in names:
        phys=pd.read_csv(physical/n/'predictions.csv')
        use_original=n in ['dynamic_node','jpeg']
        folder=CONTROL/n if use_original else physical/n
        filename='baseline.ubj' if use_original else 'model.ubj'
        column='baseline' if use_original else 'physical'
        p=pd.read_csv(folder/'predictions.csv')
        assert not p.node.duplicated().any()
        check=truth[truth.design==n][['design','node','slack_ns']].merge(p[['design','node','slack_ns',column]],on=['design','node'],validate='one_to_one',suffixes=('','_saved'))
        assert len(check)==len(p)==len(graphs[n]['endpoint_indices'])
        np.testing.assert_allclose(check.slack_ns,check.slack_ns_saved,atol=1e-9,rtol=0)
        prep=joblib.load(folder/'preprocessing.joblib');assert set(prep['train_designs'])==set(names)-{n}
        if use_original:
            g=graphs[n];ids=[g['node_ids'][i] for i in g['endpoint_indices']]
            model=xgb.Booster();model.load_model(folder/filename);model.set_param({'device':'cuda:0','nthread':4})
            raw=np.asarray(g['endpoint_constraints']);clock=raw[:,g['constraint_names'].index('clock_period_ns')]
            replay=clock-predict(model,features(g,prep,path_baseline(g)))
            np.testing.assert_allclose(replay,p.set_index('node').loc[ids,column],rtol=1e-6,atol=1e-6)
        frame=check[['design','node','slack_ns']].copy();frame['selected_slack_ns']=check[column]
        frame=frame.merge(phys[['node','physical']],on='node',validate='one_to_one')
        frames.append(frame)
        folds.append(dict(design=n,selected_model='original' if use_original else 'physical',
            physical_accuracy_pct=score(frame.slack_ns,frame.physical)['within_100ps_pct'],
            selected_accuracy_pct=score(frame.slack_ns,frame.selected_slack_ns)['within_100ps_pct'],endpoints=len(frame)))
        selected[n]=dict(model=str(folder/filename),preprocessing=str(folder/'preprocessing.joblib'),
            feature_recipe='original_endpoint_and_load_paths' if use_original else 'original_plus_SPEF_physical',
            sha256={f:digest(folder/f) for f in [filename,'preprocessing.joblib','predictions.csv']},
            training_designs=prep['train_designs'])
    pooled=pd.concat(frames,ignore_index=True);assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    assert all(digest(physical/n/f)==h for n,v in protected.items() for f,h in v.items())
    for n in ['gcd','fifo']:
        f=pooled[pooled.design==n];np.testing.assert_array_equal(f.selected_slack_ns,f.physical)
    scores={name:score(pooled.slack_ns,pooled[col]) for name,col in [('physical_baseline','physical'),('selected_configuration','selected_slack_ns')]}
    scores['reference_original_accuracy_pct']=64.6855633445088
    scores['gain_over_physical_pp']=scores['selected_configuration']['within_100ps_pct']-scores['physical_baseline']['within_100ps_pct']
    scores['protected_gcd_fifo_unchanged']=True
    scores['scope']='Retrospective selection by named test design. Not a learned router, deployable unseen-circuit selector, or unbiased generalization estimate. No retraining. Original checkpoints preserved.'
    (out/'model_manifest.json').write_text(json.dumps(dict(designs=selected,protected_hashes=protected,selection_scope=scores['scope'],source_sha256=digest(__file__)),indent=2))
    (out/'summary.json').write_text(json.dumps(scores,indent=2));pd.DataFrame(folds).to_csv(out/'fold_metrics.csv',index=False)
    pooled.to_csv(out/'predictions.csv',index=False)
    print(pd.DataFrame(folds).to_string(index=False));print(json.dumps(scores,indent=2))

if __name__=='__main__':main()
