"""Nested whole-design OOF correction of the preserved load-path XGBoost baseline.

Each pair-excluded model supplies OOF predictions in two outer folds. Neither
excluded circuit contributes labels, category fitting, or numerical scaling.
"""
import itertools
import json
from pathlib import Path
import sys
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_pinload_experiment import ROOT, digest, load_graphs, fit_preprocessing, path_baseline, score, EXPECTED_SHA
from xgboost_physical_features import prepare

OUT=ROOT/'results/xgboost_oof_correction_v1'
CONTROL=ROOT/'results/xgboost_pinload_v1'
BASE=dict(n_estimators=300,max_depth=4,learning_rate=.05,tree_method='hist',device='cuda:0',n_jobs=4,random_state=42,objective='reg:squarederror')
CORRECTION=dict(n_estimators=150,max_depth=2,learning_rate=.03,min_child_weight=100,reg_lambda=20,base_score=0.,tree_method='hist',device='cuda:0',n_jobs=4,random_state=42,objective='reg:squarederror')
SHRINK=.5
MAX_CORRECTION_NS=.2

def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False))

def features(g,prep,paths):
    idx=np.asarray(g['endpoint_indices'])
    cat=prep['categories'].transform(np.asarray(g['node_categories'],dtype=object)[idx])
    num=prep['numeric'].transform(np.asarray(g['node_numeric'],dtype=float)[idx])
    node=np.column_stack([cat,num]).astype(np.float32)
    cons=prep['constraints'].transform(np.asarray(g['endpoint_constraints'],dtype=float)).astype(np.float32)
    result=np.column_stack([node,cons,paths])
    assert np.isfinite(result).all()
    return result

def predict(model,arrays):
    return model.predict(xgb.DMatrix(arrays,nthread=4))

def train(arrays,target,params,folder):
    model=xgb.XGBRegressor(**params)
    model.fit(arrays,target)
    booster=model.get_booster()
    assert json.loads(booster.save_config())['learner']['generic_param']['device'].startswith('cuda')
    booster.save_model(folder/'model.ubj')
    check=xgb.Booster();check.load_model(folder/'model.ubj');check.set_param({'device':'cuda:0'})
    np.testing.assert_allclose(predict(booster,arrays),predict(check,arrays),rtol=1e-6,atol=1e-6)
    return booster

def main():
    start=perf_counter();assert torch.cuda.is_available();torch.set_num_threads(4)
    OUT.mkdir(exist_ok=False)
    graphs=load_graphs();names=sorted(graphs);pairs=list(itertools.combinations(names,2))
    assert len(pairs)==78
    for outer in names:
        for inner in set(names)-{outer}:
            fitted=set(names)-{outer,inner}
            assert len(fitted)==11 and outer not in fitted and inner not in fitted
    protocol=dict(dataset_sha256=EXPECTED_SHA,base=BASE,correction=CORRECTION,
        shrinkage=SHRINK,max_applied_correction_ns=MAX_CORRECTION_NS,
        target='true_residual minus pair-excluded base predicted residual',
        folds='13 outer folds. Each correction trains on 12 inner leave-one-design-out predictions; base fits exclude BOTH outer and inner. 78 unique unordered pairs.',
        inputs='Outer-train encoded endpoint structural/constraint/path features, eight SPEF physical features, and base predicted residual. No design identifier or STA timing inputs.',
        selection='All hyperparameters fixed before execution; equal endpoint weight; no early stopping; no best-seed or per-design model selection.',
        scope='Exploratory on previously inspected repaired circuits; requires physical SPEF. Not an unseen-circuit confirmation.',
        sources={p.name:digest(p) for p in [Path(__file__),Path(__file__).with_name('xgboost_physical_features.py'),Path(__file__).with_name('xgboost_pinload_experiment.py'),ROOT/'scripts/gnn_data.py']},
        baseline_hashes={n:{f:digest(CONTROL/n/f) for f in ['baseline.ubj','preprocessing.joblib','predictions.csv']} for n in names},
        versions=dict(xgboost=xgb.__version__,numpy=np.__version__),device=torch.cuda.get_device_name(0))
    write(OUT/'protocol.json',protocol)
    def status(stage,**values): write(OUT/'execution_status.json',dict(stage=stage,elapsed_seconds=perf_counter()-start,**values))
    status('preparing')
    paths={n:path_baseline(g) for n,g in graphs.items()}
    targets={};clocks={};slacks={}
    for n,g in graphs.items():
        clocks[n]=np.asarray(g['endpoint_constraints'],dtype=float)[:,g['constraint_names'].index('clock_period_ns')]
        slacks[n]=np.asarray(g['target_slack_ns'],dtype=float)
        targets[n]=(clocks[n]-slacks[n]).astype(np.float32)
    # Replay every frozen control before any new training, including endpoint order.
    frozen={};outerprep={}
    for n,g in graphs.items():
        prep=joblib.load(CONTROL/n/'preprocessing.joblib');outerprep[n]=prep
        assert set(prep['train_designs'])==set(names)-{n}
        b=xgb.Booster();b.load_model(CONTROL/n/'baseline.ubj');b.set_param({'device':'cuda:0'})
        frozen[n]=predict(b,features(g,prep,paths[n]))
        saved=pd.read_csv(CONTROL/n/'predictions.csv').set_index('node')
        ids=[g['node_ids'][i] for i in g['endpoint_indices']]
        assert saved.index.is_unique and set(ids)==set(saved.index)
        np.testing.assert_allclose(clocks[n]-frozen[n],saved.loc[ids,'baseline'],rtol=1e-6,atol=1e-6)
        np.testing.assert_allclose(slacks[n],saved.loc[ids,'slack_ns'],rtol=0,atol=1e-9)
    print('PASS: all 13 accepted baseline checkpoints and endpoint orders replayed',flush=True)
    physical,provenance=prepare(graphs);write(OUT/'physical_sources.json',provenance)
    (OUT/'pairs').mkdir();(OUT/'outer').mkdir()
    oof={}
    for number,(a,b) in enumerate(pairs,1):
        status('pair_training',pair=[a,b],completed_pairs=number-1,total_pairs=78)
        train_names=sorted(set(names)-{a,b})
        # Absent excluded graphs make any preprocessing access fail rather than leak.
        prep=fit_preprocessing({n:graphs[n] for n in train_names},train_names,expected_design_count=11)
        assert prep['numeric'].n_samples_seen_==sum(len(graphs[n]['node_ids']) for n in train_names)
        folder=OUT/'pairs'/f'{a}__{b}';folder.mkdir();joblib.dump(prep,folder/'preprocessing.joblib')
        xs={n:features(graphs[n],prep,paths[n]) for n in train_names}
        model=train(np.concatenate([xs[n] for n in train_names]),np.concatenate([targets[n] for n in train_names]),BASE,folder)
        for held in [a,b]:
            oof[(a,b,held)]=predict(model,features(graphs[held],prep,paths[held]))
            pd.DataFrame(dict(node=[graphs[held]['node_ids'][i] for i in graphs[held]['endpoint_indices']],predicted_residual_ns=oof[(a,b,held)])).to_csv(folder/f'{held}.csv',index=False)
        write(folder/'metadata.json',dict(excluded=[a,b],train_designs=train_names,saved_prediction_check='passed on fitted samples'))
        print(f'Pair {number}/78 complete: {a}, {b}',flush=True)
    tables=[];folds=[]
    for number,outer in enumerate(names,1):
        status('correction_training',outer=outer,completed_pairs=78,completed_outer=number-1)
        train_names=sorted(set(names)-{outer});prep=outerprep[outer]
        xs=[];ys=[]
        for inner in train_names:
            a,b=sorted([outer,inner]);p=oof[(a,b,inner)]
            xs.append(np.column_stack([features(graphs[inner],prep,paths[inner]),physical[inner],p]))
            ys.append(targets[inner]-p)
        folder=OUT/'outer'/outer;folder.mkdir();joblib.dump(prep,folder/'preprocessing.joblib')
        model=train(np.concatenate(xs),np.concatenate(ys),CORRECTION,folder)
        test=np.column_stack([features(graphs[outer],prep,paths[outer]),physical[outer],frozen[outer]])
        delta=np.clip(SHRINK*predict(model,test),-MAX_CORRECTION_NS,MAX_CORRECTION_NS)
        replay=xgb.Booster();replay.load_model(folder/'model.ubj');replay.set_param({'device':'cuda:0'})
        np.testing.assert_allclose(delta,np.clip(SHRINK*predict(replay,test),-MAX_CORRECTION_NS,MAX_CORRECTION_NS),rtol=1e-6,atol=1e-6)
        f=pd.DataFrame(dict(design=outer,node=[graphs[outer]['node_ids'][i] for i in graphs[outer]['endpoint_indices']],slack_ns=slacks[outer],baseline=clocks[outer]-frozen[outer],corrected=clocks[outer]-(frozen[outer]+delta),correction_residual_ns=delta))
        f.to_csv(folder/'predictions.csv',index=False);tables.append(f)
        row={m:score(f.slack_ns,f[m]) for m in ['baseline','corrected']}
        write(folder/'metrics.json',row);folds.extend(dict(design=outer,model=m,**row[m]) for m in row)
        print(outer,json.dumps(row),flush=True)
    pooled=pd.concat(tables,ignore_index=True)
    assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    summary={m:score(pooled.slack_ns,pooled[m]) for m in ['baseline','corrected']}
    for m in summary:
        summary[m]['macro_within_100ps_pct']=float(np.mean([score(g.slack_ns,g[m])['within_100ps_pct'] for _,g in pooled.groupby('design')]))
    summary['gain_pp']=summary['corrected']['within_100ps_pct']-summary['baseline']['within_100ps_pct']
    hit0=(pooled.baseline-pooled.slack_ns).abs()<=.1;hit1=(pooled.corrected-pooled.slack_ns).abs()<=.1
    summary['paired_hits']={'gained':int((~hit0&hit1).sum()),'lost':int((hit0&~hit1).sum())}
    summary['ninety_percent_achieved']=summary['corrected']['within_100ps_pct']>=90
    summary['baseline_preserved']=all(digest(CONTROL/n/f)==h for n,v in protocol['baseline_hashes'].items() for f,h in v.items())
    assert summary['baseline_preserved']
    write(OUT/'summary.json',summary);pd.DataFrame(folds).to_csv(OUT/'fold_metrics.csv',index=False)
    status('complete',completed_pairs=78,completed_outer=13)
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
