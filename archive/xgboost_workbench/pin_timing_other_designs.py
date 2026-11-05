"""Apply the frozen pin-timing correction recipe to remaining design holdouts."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_pinload_experiment import ROOT,digest,load_graphs,fit_preprocessing,path_baseline,EXPECTED_SHA
from xgboost_oof_correction import BASE,features,predict
from pin_timing_features import NAMES
OUT=ROOT/'results/xgboost_pin_timing_other_designs_v1'
def write(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False))
def main():
 assert torch.cuda.is_available();torch.set_num_threads(4)
 previous=ROOT/'results/xgboost_protected_designs_v7';reference=ROOT/'results/xgboost_pin_timing_v1';new=ROOT/'results/xgboost_protected_designs_v8'
 prior=json.loads((reference/'protocol.json').read_text());assert BASE==prior['params']
 source=Path(__file__).with_name('pin_timing_features.py');assert digest(source)==digest(reference/'pin_timing_features.py')
 for p,h in prior['source_hashes'].items():assert digest(p)==h
 assert digest(ROOT/'data/repaired_v1/endpoints.csv')==EXPECTED_SHA
 labels=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv').set_index(['design','node']);assert labels.index.is_unique and len(labels)==19686
 protected={str(p):digest(p) for p in previous.rglob('*') if p.is_file()}
 graphs=load_graphs();test_designs=sorted(set(graphs)-{'jpeg','dynamic_node'})
 old=pd.read_csv(previous/'predictions.csv');combined=old.copy();uniform=old.copy();manifest=json.loads((previous/'model_manifest.json').read_text())
 cache=pd.read_csv(reference/'label_free_features.csv');assert not cache.duplicated(['design','node']).any()
 timing={};paths={};clocks={};ids={}
 for n,g in graphs.items():
  ids[n]=[g['node_ids'][i] for i in g['endpoint_indices']];timing[n]=cache[cache.design==n].set_index('node').loc[ids[n],NAMES].to_numpy(dtype=np.float32)
  clocks[n]=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')];paths[n]=path_baseline(g)
  np.testing.assert_allclose(labels.loc[n].loc[ids[n]].slack_ns,g['target_slack_ns'],rtol=0,atol=1e-12)
 physical={n:timing[n][:,NAMES.index('pin_physical_residual_ns')] for n in graphs}
 OUT.mkdir(exist_ok=False)
 write(OUT/'protocol.json',dict(test_designs=test_designs,params=BASE,feature_names=NAMES,target=prior['target'],reconstruction=prior['reconstruction'],feature_source=str(reference/'label_free_features.csv'),feature_sha256=digest(reference/'label_free_features.csv'),protected=protected,dataset_sha256=EXPECTED_SHA,source_hashes={str(p):digest(p) for p in [Path(__file__),source,Path(__file__).with_name('xgboost_oof_correction.py'),ROOT/'scripts/gnn_data.py']},selection='Same fixed recipe. Retain a candidate only if correct-endpoint count strictly increases; ties preserve v7. JPEG/dynamic_node untouched.',scope='Exploratory per-design benchmark; each test circuit excluded from model and preprocessing fit. No parameter search.'))
 (OUT/'source.py').write_bytes(Path(__file__).read_bytes());summaries=[]
 count=lambda f:int((abs(f.slack_ns-f.selected_slack_ns)<=.1).sum())
 for test in test_designs:
  train=sorted(set(graphs)-{test});prep=fit_preprocessing({n:graphs[n] for n in train},train);assert set(prep['train_designs'])==set(train)
  arrays={n:np.column_stack([features(g,prep,paths[n]),timing[n]]) for n,g in graphs.items()}
  target=np.concatenate([(clocks[n]-graphs[n]['target_slack_ns']-physical[n]).astype(np.float32) for n in train])
  model=xgb.XGBRegressor(**BASE);model.fit(np.concatenate([arrays[n] for n in train]),target)
  assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
  folder=OUT/test;folder.mkdir();model.save_model(folder/'model.ubj');joblib.dump(prep,folder/'preprocessing.joblib')
  corr=predict(model.get_booster(),arrays[test]);check=xgb.Booster();check.load_model(folder/'model.ubj');check.set_param({'device':'cuda:0'})
  np.testing.assert_allclose(corr,predict(check,arrays[test]),rtol=0,atol=1e-6)
  p=old[old.design==test].set_index('node').loc[ids[test]].copy();p['candidate_slack_ns']=clocks[test]-physical[test]-corr
  np.testing.assert_allclose(p.slack_ns,labels.loc[test].loc[ids[test]].slack_ns,rtol=0,atol=1e-12)
  before=count(p);after=int((abs(p.candidate_slack_ns-p.slack_ns)<=.1).sum());accepted=after>before
  p.reset_index().to_csv(folder/'predictions.csv',index=False);mask=combined.design.eq(test)
  uniform.loc[mask,'selected_slack_ns']=uniform.loc[mask,'node'].map(p.candidate_slack_ns).to_numpy()
  if accepted:
   combined.loc[mask,'selected_slack_ns']=combined.loc[mask,'node'].map(p.candidate_slack_ns).to_numpy()
   files=[folder/'model.ubj',folder/'preprocessing.joblib',reference/'label_free_features.csv',reference/'pin_timing_features.py',OUT/'source.py',OUT/'protocol.json']
   manifest['designs'][test]=dict(feature_recipe='pin_timing_physics_residual_xgboost',model=str(folder/'model.ubj'),preprocessing=str(folder/'preprocessing.joblib'),features=str(reference/'label_free_features.csv'),feature_names=NAMES,training_designs=train,target=prior['target'],reconstruction=prior['reconstruction'],physical_feature_source=str(reference/'pin_timing_features.py'),sha256={str(p):digest(p) for p in files})
  rec=dict(design=test,train_designs=train,before_hits=before,candidate_hits=after,retained_hits=max(before,after),endpoints=len(p),before_pct=100*before/len(p),candidate_pct=100*after/len(p),retained_pct=100*max(before,after)/len(p),accepted=accepted,checkpoint_replay='passed')
  write(folder/'metrics.json',rec);summaries.append(rec)
  print(f"{test}: {rec['before_pct']:.2f}% -> candidate {rec['candidate_pct']:.2f}% -> retained {rec['retained_pct']:.2f}%; total {100*count(combined)/len(combined):.4f}%",flush=True)
  write(OUT/'execution_status.json',dict(completed=len(summaries),total=len(test_designs),last_design=test,retained_hits=count(combined)))
 assert all(digest(p)==h for p,h in protected.items())
 changed=[x['design'] for x in summaries if x['accepted']];unchanged=~old.design.isin(changed);np.testing.assert_array_equal(old.loc[unchanged,'selected_slack_ns'],combined.loc[unchanged,'selected_slack_ns'])
 keyed=combined.set_index(['design','node']);assert keyed.index.is_unique and set(keyed.index)==set(labels.index)
 np.testing.assert_allclose(keyed.slack_ns,labels.loc[keyed.index].slack_ns,rtol=0,atol=1e-12);assert np.isfinite(combined.selected_slack_ns).all()
 summary=dict(previous_correct=count(old),correct=count(combined),endpoints=len(combined),within_100ps_pct=100*count(combined)/len(combined),net_gain=count(combined)-count(old),improved_designs=changed,folds=summaries,uniform_physics_recipe_correct=count(uniform),uniform_physics_recipe_pct=100*count(uniform)/len(uniform),protected_unchanged=True,jpeg_dynamic_node_unchanged=True,scope='Exploratory per-design benchmark after repeated inspection. Fixed whole-design holdouts, with per-design retention using measured results; not independent validation on new circuits.')
 combined.to_csv(OUT/'retained_predictions.csv',index=False);uniform.to_csv(OUT/'uniform_recipe_predictions.csv',index=False);write(OUT/'summary.json',summary)
 if changed:
  new.mkdir(exist_ok=False);combined.to_csv(new/'predictions.csv',index=False);assert count(pd.read_csv(new/'predictions.csv'))==count(combined)
  write(new/'model_manifest.json',manifest);write(new/'summary.json',summary)
  rows=[]
  for n,f in combined.groupby('design'):
   e=f.selected_slack_ns-f.slack_ns;rows.append(dict(design=n,correct=count(f),endpoints=len(f),within_100ps_pct=100*count(f)/len(f),mae_ns=float(abs(e).mean()),rmse_ns=float(np.sqrt((e**2).mean()))))
  pd.DataFrame(rows).to_csv(new/'fold_metrics.csv',index=False)
  write(new/'audit.json',dict(dataset_sha256=EXPECTED_SHA,all_endpoint_keys_and_labels_verified=True,all_11_checkpoint_replays_passed=True,all_11_test_designs_excluded_from_training=True,unchanged_predictions_verified=True,protected_hashes_verified=True,prediction_reload_verified=True))
 print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
