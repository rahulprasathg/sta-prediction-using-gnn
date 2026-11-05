"""Bounded, training-only validation gate; never evaluates reserved outer UART labels."""
import json
import random
from pathlib import Path
import sys
import hashlib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb

ROOT=Path('/home/rahul/fyp')
sys.path.insert(0,str(ROOT/'scripts'))
from gnn_data import load_graphs, fit_preprocessing, tensorize, EXPECTED_SHA
from xgboost_pinload_experiment import path_baseline
OUT=ROOT/'results/xgboost_physical_pilot_v3'

def metrics(y,p):
    e=np.asarray(p)-np.asarray(y)
    assert np.isfinite(e).all()
    return dict(n=len(e),within_100ps_pct=float(100*np.mean(np.abs(e)<=.1)),mae_ns=float(np.abs(e).mean()))

def collision_ceiling(graphs, paths):
    """Oracle diagnostic only; never used as a training feature or model selection label."""
    groups={}
    for name,g in graphs.items():
        clock_idx=g['constraint_names'].index('clock_period_ns')
        for j,i in enumerate(g['endpoint_indices']):
            key=tuple(g['node_categories'][i])+tuple(g['node_numeric'][i])+tuple(g['endpoint_constraints'][j])+tuple(paths[name][j])
            residual=g['endpoint_constraints'][j][clock_idx]-g['target_slack_ns'][j]
            groups.setdefault(key,[]).append(residual)
    possible=total=conflict=0
    for values in groups.values():
        a=sorted(values); left=0; best=0
        for right in range(len(a)):
            while a[right]-a[left]>.2+1e-12:
                left+=1
            best=max(best,right-left+1)
        possible+=best;total+=len(a);conflict+=len(a)-best
    return dict(endpoints=total,exact_feature_collision_unavoidable_misses=conflict,
                in_sample_oracle_ceiling_pct=100*possible/total,
                note='Only identical raw-feature conflicts; not a generalization forecast or achievable accuracy estimate.')

def main():
    assert torch.cuda.is_available()
    torch.set_num_threads(4)
    OUT.mkdir(parents=True,exist_ok=False)
    graphs=load_graphs(); names=sorted(set(graphs)-{'uart'})
    random.Random(20261101).shuffle(names)
    validation=[sorted(names[k::3]) for k in range(3)]
    assert sorted(sum(validation,[]))==sorted(names)
    common=dict(n_estimators=300,max_depth=4,learning_rate=.05,tree_method='hist',device='cuda:0',n_jobs=4,random_state=42)
    configs=dict(baseline=dict(objective='reg:squarederror'),physical=dict(objective='reg:squarederror'))
    protocol=dict(dataset_sha256=EXPECTED_SHA,outer_excluded='uart',validation_designs=validation,
                  common=common,candidates=configs,budget_fits=6,rationale='Add independently extracted SPEF RC features; user authorized physical inputs.',
                  gate='Pooled and macro within-100ps improvement >=1 percentage point, improvement on >=2/3 validation folds, pooled MAE <=1.05*control. No full evaluation on failure.',
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  scope='Exploratory validation on previously inspected designs; no outer UART evaluation or new-circuit claim.')
    (OUT/'protocol.json').write_text(json.dumps(protocol,indent=2))
    # Remove reserved graph entirely before feature diagnostic/preprocessing/training.
    graphs={n:graphs[n] for n in names};paths={n:path_baseline(g) for n,g in graphs.items()}
    diagnostic=collision_ceiling(graphs,paths)
    (OUT/'diagnostic.json').write_text(json.dumps(diagnostic,indent=2));print(json.dumps(diagnostic),flush=True)
    from xgboost_physical_features import prepare
    physical, provenance=prepare(graphs)
    (OUT/'physical_sources.json').write_text(json.dumps(provenance,indent=2))
    rows=[];tables=[]
    for fold,val in enumerate(validation):
        train=sorted(set(names)-set(val))
        assert len(train)==8 and len(val)==4 and not set(train)&set(val) and 'uart' not in train+val
        # Poison validation graphs to prove preprocessing cannot consult them.
        prep=fit_preprocessing({n:graphs[n] if n in train else None for n in names},train,expected_design_count=8)
        assert prep['train_designs']==train
        assert prep['numeric'].n_samples_seen_==sum(len(graphs[n]['node_ids']) for n in train)
        order=train+val;batches={n:tensorize(graphs[n],prep) for n in order}
        xs={n:np.column_stack([b['inputs']['x'][b['inputs']['endpoint_indices']].numpy(),b['inputs']['endpoint_constraints'].numpy(),paths[n]]) for n,b in batches.items()}
        X=np.concatenate([xs[n] for n in train]);y=np.concatenate([batches[n]['target_residual'].numpy() for n in train])
        frame=pd.concat([pd.DataFrame(dict(design=n,node=batches[n]['endpoint_names'],slack_ns=batches[n]['slack_ns'])) for n in val],ignore_index=True)
        clock=np.concatenate([batches[n]['clock_period_ns'] for n in val]);test=xgb.DMatrix(np.concatenate([xs[n] for n in val]),nthread=4)
        for model_name,config in configs.items():
            train_x=np.column_stack([X,np.concatenate([physical[n] for n in train])]) if model_name=='physical' else X
            val_x=np.concatenate([xs[n] for n in val])
            if model_name=='physical': val_x=np.column_stack([val_x,np.concatenate([physical[n] for n in val])])
            test=xgb.DMatrix(val_x,nthread=4)
            model=xgb.XGBRegressor(**common,**config);model.fit(train_x,y)
            device=json.loads(model.get_booster().save_config())['learner']['generic_param']['device']
            assert device.startswith('cuda')
            p=model.get_booster().predict(test);model.save_model(OUT/f'fold_{fold}_{model_name}.ubj')
            check=xgb.Booster();check.load_model(OUT/f'fold_{fold}_{model_name}.ubj')
            check.set_param({'device':'cuda:0'})
            np.testing.assert_allclose(p,check.predict(test),rtol=1e-6,atol=1e-6)
            frame[model_name]=clock-p
            row=dict(fold=fold,model=model_name,**metrics(frame.slack_ns,frame[model_name]));rows.append(row);print(json.dumps(row),flush=True)
        frame.to_csv(OUT/f'fold_{fold}_predictions.csv',index=False);tables.append(frame)
    pooled=pd.concat(tables,ignore_index=True);assert not pooled.duplicated(['design','node']).any()
    assert len(pooled)==19592 and set(pooled.design)==set(names)
    summary={m:dict(**metrics(pooled.slack_ns,pooled[m]),macro_within_100ps_pct=float(np.mean([metrics(g.slack_ns,g[m])['within_100ps_pct'] for _,g in pooled.groupby('design')]))) for m in configs}
    df=pd.DataFrame(rows);df.to_csv(OUT/'fold_metrics.csv',index=False)
    delta=df.pivot(index='fold',columns='model',values='within_100ps_pct').eval('physical-baseline')
    b=summary['baseline'];r=summary['physical']
    passed=bool(r['within_100ps_pct']-b['within_100ps_pct']>=1 and r['macro_within_100ps_pct']-b['macro_within_100ps_pct']>=1 and (delta>0).sum()>=2 and r['mae_ns']<=1.05*b['mae_ns'])
    summary.update(gate_passed=passed,validation_fold_deltas_pp=delta.tolist(),full_evaluation_started=False,
                   checks='preprocessing isolation, train sample count, split disjointness, CUDA and six checkpoint replays passed')
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()


