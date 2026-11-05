"""Append trees to saved baseline checkpoints; nested validation selects count."""
import itertools
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_oof_correction import ROOT, CONTROL, BASE, features, predict, load_graphs, path_baseline, score, digest

OUT=ROOT/'results/xgboost_continued_v1'
PAIRS=ROOT/'results/xgboost_oof_correction_v1/pairs'
ADDITIONS=[0,25,50,100]
PARAMS={**BASE,'n_estimators':100,'learning_rate':.01}

def write(p,v): p.write_text(json.dumps(v,indent=2,allow_nan=False))

def extend(source,train_x,train_y,count):
    old=xgb.Booster();old.load_model(source);old.set_param({'device':'cuda:0','nthread':4})
    assert old.num_boosted_rounds()==300
    if count==0: return old
    model=xgb.XGBRegressor(**{**PARAMS,'n_estimators':count})
    model.fit(train_x,train_y,xgb_model=str(source))
    result=model.get_booster()
    assert result.num_boosted_rounds()==300+count
    assert result.get_dump(dump_format='json')[:300]==old.get_dump(dump_format='json'), 'Existing trees changed'
    dm=xgb.DMatrix(train_x,nthread=4)
    np.testing.assert_array_equal(result.predict(dm,iteration_range=(0,300)),old.predict(dm))
    assert json.loads(result.save_config())['learner']['generic_param']['device'].startswith('cuda')
    return result

def main():
    start=perf_counter();assert torch.cuda.is_available();torch.set_num_threads(4)
    OUT.mkdir(exist_ok=False);(OUT/'pairs').mkdir();(OUT/'outer').mkdir()
    graphs=load_graphs();names=sorted(graphs);paths={n:path_baseline(g) for n,g in graphs.items()}
    hashes={n:{f:digest(CONTROL/n/f) for f in ['baseline.ubj','preprocessing.joblib','predictions.csv']} for n in names}
    protocol=dict(base_hashes=hashes,params=PARAMS,additional_trees=ADDITIONS,original_trees=300,
        operation='XGBRegressor.fit(xgb_model=existing_checkpoint); assert original300 tree dumps and prefix predictions unchanged.',
        rule='Select highest pooled inner within100ps among additions with >=0.5pp gain, no macro tolerance decrease, and MAE<=1.02x original; otherwise add0. Ties prefer fewer trees.',
        split='For outerA, validationB uses saved model trained without A or B; continuation also excludes both. Freeze all13 selections before outer evaluation.',
        scope='Exploratory previously inspected whole-design holdouts; no new-circuit claim. Same dataset, features, target and per-endpoint weighting; no separate correction.',
        source_sha256=digest(__file__),versions={'xgboost':xgb.__version__,'numpy':np.__version__})
    write(OUT/'protocol.json',protocol)
    def status(stage,**v): write(OUT/'execution_status.json',dict(stage=stage,elapsed_seconds=perf_counter()-start,**v))
    targets={};clocks={};slacks={}
    for n,g in graphs.items():
        clocks[n]=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        slacks[n]=np.asarray(g['target_slack_ns']);targets[n]=(clocks[n]-slacks[n]).astype(np.float32)
    # Baseline replay before continuation.
    for n in names:
        prep=joblib.load(CONTROL/n/'preprocessing.joblib');assert set(prep['train_designs'])==set(names)-{n}
        model=extend(CONTROL/n/'baseline.ubj',None,None,0)
        actual=clocks[n]-predict(model,features(graphs[n],prep,paths[n]))
        saved=pd.read_csv(CONTROL/n/'predictions.csv').set_index('node')
        ids=[graphs[n]['node_ids'][i] for i in graphs[n]['endpoint_indices']]
        assert saved.index.is_unique and set(ids)==set(saved.index)
        np.testing.assert_allclose(actual,saved.loc[ids,'baseline'],rtol=1e-6,atol=1e-6)
    print('PASS: all 13 preserved baseline checkpoints replayed',flush=True)
    metrics={outer:{k:[] for k in ADDITIONS} for outer in names}
    pairs=list(itertools.combinations(names,2))
    for number,(a,b) in enumerate(pairs,1):
        status('inner_continuation',pair=[a,b],completed_pairs=number-1)
        source=PAIRS/f'{a}__{b}';meta=json.loads((source/'metadata.json').read_text())
        train_names=sorted(set(names)-{a,b});assert meta['train_designs']==train_names
        prep=joblib.load(source/'preprocessing.joblib');assert prep['train_designs']==train_names
        xs=np.concatenate([features(graphs[n],prep,paths[n]) for n in train_names])
        ys=np.concatenate([targets[n] for n in train_names])
        before=digest(source/'model.ubj');model=extend(source/'model.ubj',xs,ys,100)
        folder=OUT/'pairs'/f'{a}__{b}';folder.mkdir();model.save_model(folder/'model.ubj')
        replay=xgb.Booster();replay.load_model(folder/'model.ubj');replay.set_param({'device':'cuda:0','nthread':4})
        for outer,val in [(a,b),(b,a)]:
            dm=xgb.DMatrix(features(graphs[val],prep,paths[val]),nthread=4)
            np.testing.assert_array_equal(model.predict(dm),replay.predict(dm))
            for added in ADDITIONS:
                p=model.predict(dm,iteration_range=(0,300+added))
                e=p-(clocks[val]-slacks[val])
                metrics[outer][added].append((val,score(np.zeros(len(e)),e)))
                if added==0:
                    saved=pd.read_csv(source/f'{val}.csv')
                    np.testing.assert_allclose(p,saved.predicted_residual_ns,rtol=1e-6,atol=1e-6)
        assert before==digest(source/'model.ubj')
        write(folder/'provenance.json',dict(source=str(source/'model.ubj'),source_sha256=before,excluded=[a,b],train_designs=train_names,original300_trees_unchanged=True,replay='passed'))
        print(f'Continued inner checkpoint {number}/78: {a}, {b}',flush=True)
    selections={};inner_rows=[]
    for outer in names:
        aggregate={}
        for k,rows in metrics[outer].items():
            assert len(rows)==12 and {n for n,_ in rows}==set(names)-{outer}
            count=sum(m['endpoints'] for _,m in rows)
            aggregate[k]=dict(within_100ps_pct=sum(m['within_100ps_pct']*m['endpoints'] for _,m in rows)/count,
                mae_ns=sum(m['mae_ns']*m['endpoints'] for _,m in rows)/count,
                macro_within_100ps_pct=float(np.mean([m['within_100ps_pct'] for _,m in rows])))
            inner_rows.append(dict(outer=outer,added_trees=k,**aggregate[k]))
        base=aggregate[0]
        eligible=[k for k,m in aggregate.items() if k>0 and m['within_100ps_pct']>=base['within_100ps_pct']+.5 and m['macro_within_100ps_pct']>=base['macro_within_100ps_pct'] and m['mae_ns']<=base['mae_ns']*1.02]
        selections[outer]=max(eligible,key=lambda k:(aggregate[k]['within_100ps_pct'],-k)) if eligible else 0
    write(OUT/'selected_additions.json',selections);pd.DataFrame(inner_rows).to_csv(OUT/'inner_metrics.csv',index=False)
    print('Frozen training-only selections:',json.dumps(selections),flush=True)
    frames=[];rows=[]
    for number,outer in enumerate(names,1):
        status('outer_continuation',design=outer,completed_pairs=78,completed_outer=number-1)
        prep=joblib.load(CONTROL/outer/'preprocessing.joblib');train_names=sorted(set(names)-{outer})
        assert prep['train_designs']==train_names
        xs=np.concatenate([features(graphs[n],prep,paths[n]) for n in train_names]);ys=np.concatenate([targets[n] for n in train_names])
        model=extend(CONTROL/outer/'baseline.ubj',xs,ys,selections[outer])
        folder=OUT/'outer'/outer;folder.mkdir();model.save_model(folder/'model.ubj');joblib.dump(prep,folder/'preprocessing.joblib')
        dm=xgb.DMatrix(features(graphs[outer],prep,paths[outer]),nthread=4)
        p=model.predict(dm);base=model.predict(dm,iteration_range=(0,300))
        replay=xgb.Booster();replay.load_model(folder/'model.ubj');replay.set_param({'device':'cuda:0','nthread':4})
        np.testing.assert_array_equal(p,replay.predict(dm))
        f=pd.DataFrame(dict(design=outer,node=[graphs[outer]['node_ids'][i] for i in graphs[outer]['endpoint_indices']],slack_ns=slacks[outer],baseline=clocks[outer]-base,continued=clocks[outer]-p))
        f.to_csv(folder/'predictions.csv',index=False);frames.append(f)
        m={key:score(f.slack_ns,f[key]) for key in ['baseline','continued']};write(folder/'metrics.json',m)
        rows.extend(dict(design=outer,added_trees=selections[outer],model=key,**value) for key,value in m.items())
        print(outer,json.dumps(m),flush=True)
    f=pd.concat(frames,ignore_index=True);assert len(f)==19686 and not f.duplicated(['design','node']).any()
    summary={key:score(f.slack_ns,f[key]) for key in ['baseline','continued']}
    summary['gain_pp']=summary['continued']['within_100ps_pct']-summary['baseline']['within_100ps_pct']
    h0=(f.baseline-f.slack_ns).abs()<=.1;h1=(f.continued-f.slack_ns).abs()<=.1
    summary['paired_hits']={'gained':int((~h0&h1).sum()),'lost':int((h0&~h1).sum())}
    summary['selected_additions']=selections
    summary['original_artifacts_unchanged']=all(digest(CONTROL/n/file)==value for n,files in hashes.items() for file,value in files.items())
    assert summary['original_artifacts_unchanged']
    summary['ninety_percent_achieved']=summary['continued']['within_100ps_pct']>=90
    write(OUT/'summary.json',summary);pd.DataFrame(rows).to_csv(OUT/'fold_metrics.csv',index=False)
    status('complete',completed_pairs=78,completed_outer=13)
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
