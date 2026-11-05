"""Output-only specialists for s386/s510, preserving selected register predictions."""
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
from xgboost_oof_correction import BASE, features, predict
from jpeg_launch_candidate import NAMES

OUT=ROOT/'results/xgboost_s_output_specialists_v1'
PREVIOUS=ROOT/'results/xgboost_protected_designs_v2'
ASSEMBLED=ROOT/'results/xgboost_protected_designs_v3'
DESIGNS=['s386','s510']


def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False))


def main():
    start=perf_counter();assert torch.cuda.is_available();torch.set_num_threads(4)
    assert not OUT.exists() and not ASSEMBLED.exists()
    graphs=load_graphs();names=sorted(graphs)
    manifest=json.loads((PREVIOUS/'model_manifest.json').read_text())
    cache=ROOT/'results/xgboost_jpeg_launch_v1';cp=json.loads((cache/'protocol.json').read_text())
    for filename,h in cp['source_hashes'].items():
        p=Path(__file__).with_name(filename)
        if not p.exists():p=ROOT/'scripts'/filename
        assert digest(p)==h,filename
    assert digest(cache/'features.csv')==manifest['launch_features_sha256']
    for n,hs in json.loads((cache/'input_hashes.json').read_text()).items():
        assert digest(ROOT/'designs'/n/'constraint.sdc')==hs['sdc']
        assert digest(ROOT/'data/repaired_v1'/n/'constraint_features.csv')==hs['constraints']
    frozen={str(p):digest(p) for p in PREVIOUS.rglob('*') if p.is_file()}
    for n,m in manifest['designs'].items():
        folder=Path(m['model']).parent
        for f,h in m['sha256'].items():assert digest(folder/f)==h;frozen[str(folder/f)]=h
    raw=pd.read_csv(cache/'features.csv');assert len(raw)==19686 and not raw.duplicated(['design','node']).any()
    raw=raw.set_index(['design','node']);extra={};ids={};masks={};clocks={};targets={}
    for n,g in graphs.items():
        ids[n]=[g['node_ids'][i] for i in g['endpoint_indices']]
        assert set(raw.loc[n].index)==set(ids[n])
        extra[n]=raw.loc[[(n,i) for i in ids[n]],NAMES].to_numpy(np.float32)
        # Routing uses the input graph's node kind, never error, slack, or a timing report.
        kind=g['categorical_names'].index('node_kind')
        masks[n]=np.array([g['node_categories'][i][kind]=='output' for i in g['endpoint_indices']])
        assert masks[n].any() and (~masks[n]).any()
        np.testing.assert_array_equal(masks[n],[i.startswith('port:') for i in ids[n]])
        clocks[n]=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        targets[n]=(clocks[n]-np.asarray(g['target_slack_ns'])).astype(np.float32)
    physical,provenance=prepare(graphs);assert provenance==manifest['physical_sources']
    paths={n:path_baseline(g) for n,g in graphs.items()}

    def matrix(n,prep,recipe='launch'):
        a=features(graphs[n],prep,paths[n])
        if recipe in ('physical','launch'):a=np.column_stack([a,physical[n]])
        if recipe=='launch':a=np.column_stack([a,extra[n]])
        return a

    previous=pd.read_csv(PREVIOUS/'predictions.csv');assert len(previous)==19686 and not previous.duplicated(['design','node']).any()
    previous_index=previous.set_index(['design','node'])
    # Replay each retained source before touching the new candidate files.
    for n,m in manifest['designs'].items():
        prep=joblib.load(m['preprocessing']);assert set(prep['train_designs'])==set(names)-{n}
        model=xgb.Booster();model.load_model(m['model']);model.set_param({'device':'cuda:0','nthread':4})
        old=previous_index.loc[[(n,i) for i in ids[n]]]
        np.testing.assert_allclose(old.slack_ns,graphs[n]['target_slack_ns'],rtol=0,atol=1e-9)
        np.testing.assert_allclose(clocks[n]-predict(model,matrix(n,prep,m['feature_recipe'])),old.selected_slack_ns,rtol=0,atol=1e-6)
    OUT.mkdir()
    write(OUT/'protocol.json',dict(designs=DESIGNS,params=BASE,source_sha256=digest(__file__),
        source_recipe_hashes=cp['source_hashes'],dataset_sha256=EXPECTED_SHA,
        previous_manifest_sha256=digest(PREVIOUS/'model_manifest.json'),frozen_hashes=frozen,
        feature_names_added=NAMES,cached_features_sha256=digest(cache/'features.csv'),physical_sources=provenance,
        training='One output-port-only regressor per held-out design, fitted on outputs from the other 12 designs. Same fixed settings. Preprocessing fitted on training designs only.',
        routing='Use output specialist for output ports; retain selected model for register endpoints. Routing based solely on node kind.',
        selection='Use hybrid only if total held-out hit count increases. This is retrospective exploratory selection.',
        scope=manifest['scope'],gpu=torch.cuda.get_device_name(0)))
    combined=previous.copy();rows=[];newmanifest=json.loads(json.dumps(manifest));accepted=[]
    for n in DESIGNS:
        folder=OUT/n;folder.mkdir();train=sorted(set(names)-{n})
        prep=fit_preprocessing({k:graphs[k] for k in train},train)
        assert set(prep['train_designs'])==set(train)
        arrays={k:matrix(k,prep) for k in names}
        x=np.concatenate([arrays[k][masks[k]] for k in train]);y=np.concatenate([targets[k][masks[k]] for k in train])
        assert len(x)==sum(int(masks[k].sum()) for k in train)
        joblib.dump(prep,folder/'preprocessing.joblib')
        model=xgb.XGBRegressor(**BASE);model.fit(x,y)
        assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
        model.save_model(folder/'output_model.ubj')
        predicted=predict(model.get_booster(),arrays[n][masks[n]])
        replay=xgb.Booster();replay.load_model(folder/'output_model.ubj');replay.set_param({'device':'cuda:0','nthread':4})
        np.testing.assert_allclose(predicted,predict(replay,arrays[n][masks[n]]),rtol=0,atol=1e-6)
        old=previous_index.loc[[(n,i) for i in ids[n]]].reset_index()
        old['candidate']=old.selected_slack_ns.to_numpy().copy()
        old.loc[masks[n],'candidate']=clocks[n][masks[n]]-predicted
        np.testing.assert_array_equal(old.loc[~masks[n],'candidate'],old.loc[~masks[n],'selected_slack_ns'])
        old['is_output']=masks[n];old.to_csv(folder/'predictions.csv',index=False)
        old_hits=int((abs(old.selected_slack_ns-old.slack_ns)<=.1).sum())
        new_hits=int((abs(old.candidate-old.slack_ns)<=.1).sum());keep=new_hits>old_hits
        report=dict(design=n,train_designs=train,training_output_endpoints=len(x),
            previous=score(old.slack_ns,old.selected_slack_ns),candidate=score(old.slack_ns,old.candidate),
            old_hits=old_hits,new_hits=new_hits,output_hits=int((abs(old.loc[masks[n],'candidate']-old.loc[masks[n],'slack_ns'])<=.1).sum()),
            unchanged_register_predictions=True,checkpoint_replay='passed',selected=keep)
        write(folder/'metrics.json',report);rows.append(report);print(json.dumps(report),flush=True)
        if keep:
            accepted.append(n)
            mapping=old.set_index('node').candidate
            select=combined.design.eq(n);combined.loc[select,'selected_slack_ns']=combined.loc[select,'node'].map(mapping).to_numpy()
            newmanifest['designs'][n]=dict(feature_recipe='output_specialist_with_retained_register_model',
                routing='node_kind == output',register_model=manifest['designs'][n],
                output_model=str(folder/'output_model.ubj'),output_preprocessing=str(folder/'preprocessing.joblib'),
                output_feature_recipe='launch',training_designs=train,
                sha256={f:digest(folder/f) for f in ['output_model.ubj','preprocessing.joblib','predictions.csv']})
    unchanged=~previous.design.isin(accepted)
    np.testing.assert_array_equal(combined.loc[unchanged,'selected_slack_ns'],previous.loc[unchanged,'selected_slack_ns'])
    assert all(digest(p)==h for p,h in frozen.items())
    summary=dict(previous=score(previous.slack_ns,previous.selected_slack_ns),
        selected_configuration=score(combined.slack_ns,combined.selected_slack_ns),accepted_designs=accepted,
        scope=manifest['scope'],protected_files_unchanged=True,other_design_predictions_unchanged=True,
        elapsed_seconds=perf_counter()-start)
    write(OUT/'summary.json',summary)
    if accepted:
        ASSEMBLED.mkdir();combined.to_csv(ASSEMBLED/'predictions.csv',index=False)
        table=[]
        for n,p in combined.groupby('design'):
            table.append(dict(design=n,endpoints=len(p),correct=int((abs(p.selected_slack_ns-p.slack_ns)<=.1).sum()),**score(p.slack_ns,p.selected_slack_ns)))
        pd.DataFrame(table).to_csv(ASSEMBLED/'fold_metrics.csv',index=False)
        write(ASSEMBLED/'summary.json',summary);write(ASSEMBLED/'model_manifest.json',newmanifest)
        (ASSEMBLED/'README.md').write_text('# Exploratory output-specialist selection\n\n'+manifest['scope']+'\n\nOnly improved s386/s510 hybrids selected; all other predictions unchanged. See experiment metrics for counts.\n')
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()
