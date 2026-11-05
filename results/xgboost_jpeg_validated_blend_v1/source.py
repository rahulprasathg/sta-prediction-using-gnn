"""Select one blend weight on non-JPEG inner holdouts; evaluate JPEG once."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_pinload_experiment import ROOT,digest,load_graphs,path_baseline,fit_preprocessing,score
from xgboost_oof_correction import BASE,features,predict

OUT=ROOT/'results/xgboost_jpeg_validated_blend_v1'
OLD=ROOT/'results/xgboost_protected_designs_v4'
NEW=ROOT/'results/xgboost_protected_designs_v5'
WEIGHTS=[0.,.25,.5,.75,1.]

def write(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False))

def main():
    assert not OUT.exists() and not NEW.exists();assert torch.cuda.is_available();torch.set_num_threads(4)
    graphs=load_graphs();train=sorted(set(graphs)-{'jpeg'})
    recipe=ROOT/'results/xgboost_jpeg_elmore_v1'
    protocol=json.loads((recipe/'protocol.json').read_text())
    for filename,h in protocol['source_hashes'].items():assert digest(Path(__file__).with_name(filename))==h
    raw=pd.read_csv(recipe/'label_free_features.csv');cols=raw.columns[2:].tolist()
    assert len(raw)==19686 and not raw.duplicated(['design','node']).any();raw=raw.set_index(['design','node'])
    extra={};paths={};ids={};clock={};targets={}
    for n,g in graphs.items():
        ids[n]=[g['node_ids'][i] for i in g['endpoint_indices']]
        assert set(raw.loc[n].index)==set(ids[n])
        extra[n]=raw.loc[[(n,i) for i in ids[n]],cols].to_numpy(np.float32)
        paths[n]=path_baseline(g)
        clock[n]=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        if n!='jpeg':targets[n]=(clock[n]-np.asarray(g['target_slack_ns'])).astype(np.float32)
    frozen={str(p):digest(p) for root in (OLD,recipe,ROOT/'results/xgboost_pinload_v1/jpeg') for p in root.rglob('*') if p.is_file()}
    OUT.mkdir();write(OUT/'protocol.json',dict(outer_holdout='jpeg',inner_designs=train,weights=WEIGHTS,params=BASE,
        selection='Max pooled non-JPEG inner-holdout hits, tie prefer lower corrected-model weight. No JPEG labels used for weight selection.',
        source_sha256=digest(__file__),corrected_feature_sha256=digest(recipe/'label_free_features.csv'),
        corrected_protocol_sha256=digest(recipe/'protocol.json'),frozen_hashes=frozen,
        scope='Exploratory on repeatedly inspected circuits; inner fits exclude JPEG and their own validation design. No test-label weight tuning.'))
    frames=[]
    for i,n in enumerate(train,1):
        fitted=sorted(set(train)-{n});folder=OUT/n;folder.mkdir()
        pair=ROOT/'results/xgboost_oof_correction_v1/pairs'/('__'.join(sorted(['jpeg',n])))
        meta=json.loads((pair/'metadata.json').read_text());assert set(meta['excluded'])=={'jpeg',n}
        prep=joblib.load(pair/'preprocessing.joblib');assert set(prep['train_designs'])==set(fitted)
        base=xgb.Booster();base.load_model(pair/'model.ubj');base.set_param({'device':'cuda:0','nthread':4})
        bp=predict(base,features(graphs[n],prep,paths[n]))
        saved=pd.read_csv(pair/(n+'.csv')).set_index('node').loc[ids[n]]
        np.testing.assert_allclose(bp,saved.predicted_residual_ns,rtol=0,atol=1e-6)
        matrices={k:np.column_stack([features(graphs[k],prep,paths[k]),extra[k]]) for k in fitted+[n]}
        model=xgb.XGBRegressor(**BASE);model.fit(np.concatenate([matrices[k] for k in fitted]),np.concatenate([targets[k] for k in fitted]))
        assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
        model.save_model(folder/'model.ubj');joblib.dump(prep,folder/'preprocessing.joblib')
        cp=predict(model.get_booster(),matrices[n]);replay=xgb.Booster();replay.load_model(folder/'model.ubj');replay.set_param({'device':'cuda:0'})
        np.testing.assert_allclose(cp,predict(replay,matrices[n]),rtol=0,atol=1e-6)
        frame=pd.DataFrame(dict(design=n,node=ids[n],slack_ns=graphs[n]['target_slack_ns'],baseline=clock[n]-bp,corrected=clock[n]-cp))
        frame.to_csv(folder/'predictions.csv',index=False);frames.append(frame)
        write(folder/'training.json',dict(train_designs=fitted,excluded=['jpeg',n],reused_baseline_sha256=digest(pair/'model.ubj')))
        print('Validation',i,'/12:',n,flush=True)
    val=pd.concat(frames,ignore_index=True);assert len(val)==15283 and 'jpeg' not in set(val.design)
    trials=[]
    for w in WEIGHTS:
        pred=(1-w)*val.baseline+w*val.corrected
        trials.append(dict(weight=w,hits=int((abs(pred-val.slack_ns)<=.1).sum()),**score(val.slack_ns,pred)))
    chosen=max(trials,key=lambda x:(x['hits'],-x['weight']))['weight']
    write(OUT/'frozen_selection.json',dict(weight=chosen,trials=trials,selection_designs=train))
    print('Frozen non-JPEG selection:',chosen,flush=True)
    # JPEG evaluation starts only after weight is frozen on disk.
    predictions=[]
    for folder,filename,augmented in [(ROOT/'results/xgboost_pinload_v1/jpeg','baseline.ubj',False),(recipe,'model.ubj',True)]:
        prep=joblib.load(folder/'preprocessing.joblib');assert set(prep['train_designs'])==set(train)
        x=features(graphs['jpeg'],prep,paths['jpeg'])
        if augmented:x=np.column_stack([x,extra['jpeg']])
        model=xgb.Booster();model.load_model(folder/filename);model.set_param({'device':'cuda:0'})
        predictions.append(clock['jpeg']-predict(model,x))
    old=pd.read_csv(OLD/'predictions.csv');p=old[old.design=='jpeg'].set_index('node').loc[ids['jpeg']].copy()
    np.testing.assert_allclose(predictions[0],p.selected_slack_ns,rtol=0,atol=1e-6)
    np.testing.assert_allclose(p.slack_ns,graphs['jpeg']['target_slack_ns'],rtol=0,atol=1e-9)
    p['candidate']=(1-chosen)*predictions[0]+chosen*predictions[1]
    p.reset_index().to_csv(OUT/'predictions.csv',index=False)
    hits=lambda v:int((abs(v-p.slack_ns)<=.1).sum())
    accept=hits(p.candidate)>hits(p.selected_slack_ns)
    assembled=old.copy();mask=assembled.design.eq('jpeg');assembled.loc[mask,'selected_slack_ns']=assembled.loc[mask,'node'].map(p.candidate).to_numpy()
    np.testing.assert_array_equal(assembled.loc[~mask,'selected_slack_ns'],old.loc[~mask,'selected_slack_ns'])
    assert all(digest(path)==h for path,h in frozen.items())
    retained=assembled if accept else old
    summary=dict(weight=chosen,jpeg_previous=score(p.slack_ns,p.selected_slack_ns),jpeg_candidate=score(p.slack_ns,p.candidate),
        previous_hits=hits(p.selected_slack_ns),candidate_hits=hits(p.candidate),accepted=accept,
        overall_previous=score(old.slack_ns,old.selected_slack_ns),overall_candidate=score(assembled.slack_ns,assembled.selected_slack_ns),
        overall_retained=score(retained.slack_ns,retained.selected_slack_ns),all_other_predictions_unchanged=True,protected_files_unchanged=True)
    write(OUT/'summary.json',summary)
    table=[]
    for n,pn in retained.groupby('design'):
        table.append(dict(design=n,correct=int((abs(pn.selected_slack_ns-pn.slack_ns)<=.1).sum()),**score(pn.slack_ns,pn.selected_slack_ns)))
    pd.DataFrame(table).to_csv(OUT/'retained_all_design_accuracy.csv',index=False)
    if accept:
        NEW.mkdir();retained.to_csv(NEW/'predictions.csv',index=False);write(NEW/'summary.json',summary)
        manifest=json.loads((OLD/'model_manifest.json').read_text())
        manifest['designs']['jpeg']=dict(feature_recipe='fixed_validated_blend',baseline=manifest['designs']['jpeg'],
            corrected_model=str(recipe/'model.ubj'),corrected_preprocessing=str(recipe/'preprocessing.joblib'),
            corrected_features=str(recipe/'label_free_features.csv'),corrected_weight=chosen,
            sha256={f:digest(recipe/f) for f in ['model.ubj','preprocessing.joblib','label_free_features.csv']},
            selection=str(OUT/'frozen_selection.json'),selection_sha256=digest(OUT/'frozen_selection.json'))
        write(NEW/'model_manifest.json',manifest);pd.DataFrame(table).to_csv(NEW/'fold_metrics.csv',index=False)
    (OUT/'source.py').write_bytes(Path(__file__).read_bytes());print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
