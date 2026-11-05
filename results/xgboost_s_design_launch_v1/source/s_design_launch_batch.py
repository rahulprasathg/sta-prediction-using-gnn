"""Fixed s510 recipe for remaining s-designs; explicit retrospective assembly."""
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_pinload_experiment import ROOT, digest, load_graphs, fit_preprocessing, path_baseline, score, EXPECTED_SHA
from xgboost_physical_features import prepare
from xgboost_oof_correction import features, predict, BASE
from jpeg_launch_candidate import NAMES, launch_tests

OUT=ROOT/'results/xgboost_s_design_launch_v1'
ASSEMBLED=ROOT/'results/xgboost_protected_designs_v2'
DESIGNS=['s298','s344','s386','s400']
PHYS=ROOT/'results/xgboost_physical_full_v1'
ORIGINAL=ROOT/'results/xgboost_pinload_v1'
SCOPE=('Exploratory per-design model selection after inspecting held-out test results. '
       'Not a learned selector or validated unseen-circuit accuracy. Each model excludes '
       'its evaluated design from fitting. Original single-model baseline is reported separately.')


def write(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False))


def main():
    start=perf_counter();assert torch.cuda.is_available();torch.set_num_threads(4)
    assert not OUT.exists() and not ASSEMBLED.exists(), 'Refusing overwrite'
    graphs=load_graphs();names=sorted(graphs);launch_tests()
    cache=ROOT/'results/xgboost_jpeg_launch_v1'
    cp=json.loads((cache/'protocol.json').read_text())
    for filename,h in cp['source_hashes'].items():
        p=Path(__file__).with_name(filename)
        if not p.is_file():p=ROOT/'scripts'/filename
        assert digest(p)==h,filename
    for n,hs in json.loads((cache/'input_hashes.json').read_text()).items():
        assert digest(ROOT/'designs'/n/'constraint.sdc')==hs['sdc']
        assert digest(ROOT/'data/repaired_v1'/n/'constraint_features.csv')==hs['constraints']
    s510=ROOT/'results/xgboost_s510_launch_v1'
    sp=json.loads((s510/'protocol.json').read_text())
    assert sp['params']==BASE and sp['added_features']==NAMES
    assert digest(cache/'features.csv')==sp['cached_feature_sha256']
    frozen={str(p):digest(p) for root in [ORIGINAL,PHYS,ROOT/'results/xgboost_protected_designs_v1',s510]
            for p in root.rglob('*') if p.is_file()}
    raw=pd.read_csv(cache/'features.csv');assert len(raw)==19686 and not raw.duplicated(['design','node']).any()
    raw=raw.set_index(['design','node']);extra={};clocks={};targets={};ids={}
    for n,g in graphs.items():
        ids[n]=[g['node_ids'][i] for i in g['endpoint_indices']]
        assert set(raw.loc[n].index)==set(ids[n])
        extra[n]=raw.loc[[(n,i) for i in ids[n]],NAMES].to_numpy(np.float32)
        assert np.isfinite(extra[n]).all()
        clocks[n]=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        targets[n]=(clocks[n]-np.asarray(g['target_slack_ns'])).astype(np.float32)
    physical,provenance=prepare(graphs)
    assert provenance==sp['physical_sources']
    paths={n:path_baseline(g) for n,g in graphs.items()}

    def load_predictions(folder,n):
        p=pd.read_csv(folder/'predictions.csv').set_index('node')
        assert p.index.is_unique and set(p.index)==set(ids[n]) and set(p.design)=={n}
        p=p.loc[ids[n]]
        np.testing.assert_allclose(p.slack_ns,graphs[n]['target_slack_ns'],rtol=0,atol=1e-9)
        return p

    def hits(p,column):return int((abs(p[column]-p.slack_ns)<=.1).sum())

    def matrix(n,prep,recipe):
        a=features(graphs[n],prep,paths[n])
        if recipe in ('physical','launch'):a=np.column_stack([a,physical[n]])
        if recipe=='launch':a=np.column_stack([a,extra[n]])
        return a

    def replay(n,folder,recipe,filename,column):
        prep=joblib.load(folder/'preprocessing.joblib');assert set(prep['train_designs'])==set(names)-{n}
        model=xgb.Booster();model.load_model(folder/filename);model.set_param({'device':'cuda:0','nthread':4})
        p=load_predictions(folder,n)
        np.testing.assert_allclose(clocks[n]-predict(model,matrix(n,prep,recipe)),p[column],rtol=0,atol=1e-6)
        return p

    OUT.mkdir();write(OUT/'protocol.json',dict(designs=DESIGNS,params=BASE,added_features=NAMES,
        dataset_sha256=EXPECTED_SHA,source_sha256=digest(__file__),s510_protocol_sha256=digest(s510/'protocol.json'),
        cached_features_sha256=digest(cache/'features.csv'),physical_sources=provenance,
        frozen_artifact_hashes=frozen,scope=SCOPE,device=torch.cuda.get_device_name(0),
        training='Four fixed fits, each using the other 12 designs. No tuning, early stopping, or test-label fitting.',
        selection='Compare with best original/physical per design; ties keep existing physical. Strict hit-count improvement required to use candidate. GCD/FIFO forced to preserved physical models.'))
    selections={};before={};frames=[];rows=[]
    for n in names:
        p=load_predictions(PHYS/n,n)
        recipe='original' if hits(p,'baseline')>hits(p,'physical') else 'physical'
        if n in ('gcd','fifo'):recipe='physical'
        selections[n]=(ORIGINAL/n,'original','baseline.ubj','baseline') if recipe=='original' else (PHYS/n,'physical','model.ubj','physical')
        before[n]=p['baseline' if recipe=='original' else 'physical'].to_numpy()
    assert abs(score(np.concatenate([graphs[n]['target_slack_ns'] for n in names]),np.concatenate([before[n] for n in names]))['within_100ps_pct']-65.87930508991161)<1e-9
    candidate_rows=[]
    for n in DESIGNS:
        folder=OUT/n;folder.mkdir();train=sorted(set(names)-{n})
        prep=fit_preprocessing({k:graphs[k] for k in train},train);assert set(prep['train_designs'])==set(train)
        arrays={k:matrix(k,prep,'launch') for k in names}
        joblib.dump(prep,folder/'preprocessing.joblib')
        write(folder/'training.json',dict(test_design=n,train_designs=train,params=BASE,feature_recipe='launch'))
        model=xgb.XGBRegressor(**BASE)
        model.fit(np.concatenate([arrays[k] for k in train]),np.concatenate([targets[k] for k in train]))
        assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
        model.save_model(folder/'model.ubj')
        p=load_predictions(PHYS/n,n).copy();p['candidate']=clocks[n]-predict(model.get_booster(),arrays[n])
        p.reset_index().to_csv(folder/'predictions.csv',index=False)
        replay(n,folder,'launch','model.ubj','candidate')
        best_col=selections[n][3];old=hits(p,best_col);new=hits(p,'candidate')
        accepted=new>old
        if accepted:selections[n]=(folder,'launch','model.ubj','candidate')
        metrics={m:score(p.slack_ns,p[m]) for m in ('baseline','physical','candidate')}
        metrics.update(best_existing_hits=old,candidate_hits=new,selected_for_exploratory_configuration=accepted)
        write(folder/'metrics.json',metrics)
        row=dict(design=n,endpoints=len(p),best_existing_accuracy=old/len(p)*100,
                 candidate_accuracy=new/len(p)*100,retained_accuracy=max(old,new)/len(p)*100,selected_candidate=accepted)
        candidate_rows.append(row);print(json.dumps(row),flush=True)
    # Reuse the already audited s510 candidate; do not refit it or choose a new seed.
    p=replay('s510',s510,'launch','model.ubj','candidate')
    assert hits(p,'candidate')==7
    selections['s510']=(s510,'launch','model.ubj','candidate')
    candidate_rows.append(dict(design='s510',endpoints=13,best_existing_accuracy=5/13*100,
                               candidate_accuracy=7/13*100,retained_accuracy=7/13*100,selected_candidate=True))
    pd.DataFrame(candidate_rows).to_csv(OUT/'comparison.csv',index=False)
    # Full reconstruction validates every chosen checkpoint, including all proposed switches.
    manifest={}
    for n,(folder,recipe,filename,column) in selections.items():
        p=replay(n,folder,recipe,filename,column)
        current=pd.DataFrame(dict(design=n,node=ids[n],slack_ns=p.slack_ns.to_numpy(),
            selected_slack_ns=p[column].to_numpy(),previous_best_selection_ns=before[n]))
        original=load_predictions(ORIGINAL/n,n);current['original_baseline_ns']=original.baseline.to_numpy()
        if n in ('gcd','fifo'):
            np.testing.assert_array_equal(current.selected_slack_ns,load_predictions(PHYS/n,n).physical)
        frames.append(current)
        rows.append(dict(design=n,model=recipe,endpoints=len(p),correct=hits(p,column),accuracy_pct=score(p.slack_ns,p[column])['within_100ps_pct']))
        manifest[n]=dict(model=str(folder/filename),preprocessing=str(folder/'preprocessing.joblib'),
            feature_recipe=recipe,prediction_column=column,
            training_designs=joblib.load(folder/'preprocessing.joblib')['train_designs'],
            sha256={f:digest(folder/f) for f in (filename,'preprocessing.joblib','predictions.csv')})
    pooled=pd.concat(frames,ignore_index=True);assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    truth=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv').set_index(['design','node']).sort_index()
    np.testing.assert_allclose(pooled.set_index(['design','node']).sort_index().slack_ns,truth.slack_ns,rtol=0,atol=1e-9)
    assert all(digest(p)==h for p,h in frozen.items()),'Protected artifact changed'
    summary={label:score(pooled.slack_ns,pooled[col]) for label,col in
             [('original_single_model_baseline','original_baseline_ns'),('previous_best_selection','previous_best_selection_ns'),('selected_configuration','selected_slack_ns')]}
    summary.update(scope=SCOPE,all_13_selected_checkpoints_replayed=True,protected_artifacts_unchanged=True,
                   elapsed_seconds=perf_counter()-start)
    ASSEMBLED.mkdir();pooled.to_csv(ASSEMBLED/'predictions.csv',index=False)
    pd.DataFrame(rows).to_csv(ASSEMBLED/'fold_metrics.csv',index=False)
    write(ASSEMBLED/'summary.json',summary)
    write(ASSEMBLED/'model_manifest.json',dict(designs=manifest,scope=SCOPE,dataset_sha256=EXPECTED_SHA,
        launch_features_file=str(cache/'features.csv'),launch_features_sha256=digest(cache/'features.csv'),
        physical_sources=provenance,source_sha256=digest(__file__)))
    report='# Exploratory s-design comparison\n\n'+SCOPE+'\n\n'
    report+='Fixed s510 recipe applied to s298, s344, s386 and s400. s510 checkpoint reused.\n\n'
    report+='| Design | Best existing % | Candidate % | Retained % |\n|---|---:|---:|---:|\n'
    for row in candidate_rows:
        report+=f"| {row['design']} | {row['best_existing_accuracy']:.2f} | {row['candidate_accuracy']:.2f} | {row['retained_accuracy']:.2f} |\n"
    report+=f"\nOriginal uniform baseline: {summary['original_single_model_baseline']['within_100ps_pct']:.6f}%.\n"
    report+=f"\nAssembled selection: {summary['selected_configuration']['within_100ps_pct']:.6f}% on 19,686 endpoints.\n"
    report+='\nGCD/FIFO unchanged. All selected checkpoint replays and label alignment passed. Existing models preserved.\n'
    (ASSEMBLED/'README.md').write_text(report);write(OUT/'summary.json',summary)
    # Keep a runnable source snapshot with the experiment, without editing the old sources.
    archive=OUT/'source';archive.mkdir()
    for filename in [Path(__file__).name,'jpeg_launch_candidate.py','jpeg_liberty_candidate.py',
                     'xgboost_pinload_experiment.py','xgboost_physical_features.py','xgboost_oof_correction.py']:
        src=Path(__file__).with_name(filename);(archive/filename).write_bytes(src.read_bytes())
    write(OUT/'source_hashes.json',{p.name:digest(p) for p in archive.iterdir()})
    print(pd.DataFrame(rows).to_string(index=False),flush=True);print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()
