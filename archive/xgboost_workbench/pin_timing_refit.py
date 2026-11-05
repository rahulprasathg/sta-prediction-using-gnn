"""Fixed physics-residual correction on JPEG and dynamic_node whole-design holdouts."""
import json,re
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from pin_timing_features import read_pin_tables,extract,tests,NAMES
from xgboost_pinload_experiment import ROOT,LIB,digest,load_graphs,read_liberty,fit_preprocessing,path_baseline
from xgboost_oof_correction import features,predict,BASE
OUT=ROOT/'results/xgboost_pin_timing_v1'
def write(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False))
def main():
 assert torch.cuda.is_available();torch.set_num_threads(4);OUT.mkdir(exist_ok=True)
 tables=read_pin_tables();tests(tables);lib=read_liberty(LIB);graphs=load_graphs();manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text())
 src=json.loads((ROOT/'results/xgboost_jpeg_elmore_v1/protocol.json').read_text())['sources']; oldroot=ROOT/'results/xgboost_protected_designs_v6'
 protected={str(p):digest(p) for p in oldroot.rglob('*') if p.is_file()}
 protocol=dict(test_designs=['jpeg','dynamic_node'],params=BASE,target='(clock_period_ns - slack_ns) - pin_physical_residual_ns',reconstruction='clock_period_ns - pin_physical_residual_ns - predicted_correction',feature_names=NAMES,sources=src,protected=protected,source_hashes={str(p):digest(p) for p in [Path(__file__),Path(__file__).with_name('pin_timing_features.py'),LIB,ROOT/'constraints/benchmark_v1/profile.tcl']},scope='Exploratory per-design benchmark. Fixed refits; test design excluded from model fitting and preprocessing. No parameter or calibration search. Physics features use netlist, SPEF, Liberty and constraints only.',approximations='Lumped total capacitance for cell LUT; first-moment RC wire delay/slew rather than OpenSTA effective capacitance/DMP waveforms. Ideal clock transitions 0.040 ns, input BUF_X1 at 0.040 ns, setup uncertainty 0.050 ns from the fixed profile.')
 if (OUT/'protocol.json').exists():
  original=json.loads((OUT/'protocol.json').read_text());protocol['prior_source_hashes']=original['source_hashes']
  assert original['params']==protocol['params'] and original['protected']==protected
  feature_path=str(Path(__file__).with_name('pin_timing_features.py'));assert original['source_hashes'][feature_path]==protocol['source_hashes'][feature_path]
 write(OUT/'protocol.json',protocol)
 for file in [Path(__file__),Path(__file__).with_name('pin_timing_features.py')]: (OUT/file.name).write_bytes(file.read_bytes())
 timing={}; paths={}; frames=[]; coverage={}
 for n,full in graphs.items():
  rec=manifest['designs'][n];net=Path(rec['sources']['netlist']);sp=Path(src['sources'][n]['spef']);assert digest(net)==rec['sha256']['netlist'] and digest(sp)==src['sources'][n]['spef_sha256']
  script=Path(rec['sources']['checks']).parent/'validate_sta.tcl'
  if not script.exists():script=script.with_name('run.tcl')
  text=script.read_text(); sdc=Path(re.search(r'^read_sdc\s+(\S+)',text,re.M)[1]); assert 'source /home/rahul/fyp/constraints/benchmark_v1/profile.tcl' in text
  g={k:full[k] for k in ['node_ids','edges','register_indices','endpoint_indices']};constraints=pd.read_csv(ROOT/'data/repaired_v1'/n/'constraint_features.csv').set_index('node')
  cache=OUT/('features_'+n+'.npz'); meta=OUT/('coverage_'+n+'.json')
  if cache.exists() and meta.exists():
   timing[n]=np.load(cache)['features'];coverage[n]=json.loads(meta.read_text());print('Resumed features:',n,flush=True)
  else:
   timing[n],coverage[n]=extract(n,g,net.read_text(),sdc.read_text(),constraints,sp,tables,lib)
   np.savez(cache,features=timing[n]);write(meta,coverage[n])
  coverage[n].update(sdc=str(sdc),sdc_sha256=digest(sdc));paths[n]=path_baseline(full)
  f=pd.DataFrame(timing[n],columns=NAMES);f.insert(0,'node',[g['node_ids'][i] for i in g['endpoint_indices']]);f.insert(0,'design',n);frames.append(f)
  print('Pin timing features:',n,coverage[n],flush=True)
 pd.concat(frames,ignore_index=True).to_csv(OUT/'label_free_features.csv',index=False);write(OUT/'coverage.json',coverage)
 old=pd.read_csv(oldroot/'predictions.csv');combined=old.copy(); summaries=[]
 for test in protocol['test_designs']:
  train=sorted(set(graphs)-{test});prep=fit_preprocessing({n:graphs[n] for n in train},train); assert test not in prep['train_designs']
  arrays={n:np.column_stack([features(g,prep,paths[n]),timing[n]]) for n,g in graphs.items()}
  clock={n:np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')] for n,g in graphs.items()}
  physical={n:timing[n][:,NAMES.index('pin_physical_residual_ns')] for n in graphs}
  target=np.concatenate([(clock[n]-graphs[n]['target_slack_ns']-physical[n]).astype(np.float32) for n in train])
  model=xgb.XGBRegressor(**BASE);model.fit(np.concatenate([arrays[n] for n in train]),target)
  folder=OUT/test;folder.mkdir(exist_ok=False);model.save_model(folder/'model.ubj');joblib.dump(prep,folder/'preprocessing.joblib')
  corr=predict(model.get_booster(),arrays[test]);replay=xgb.Booster();replay.load_model(folder/'model.ubj');replay.set_param({'device':'cuda:0'});np.testing.assert_allclose(corr,predict(replay,arrays[test]),rtol=0,atol=1e-6)
  g=graphs[test];ids=[g['node_ids'][i] for i in g['endpoint_indices']];p=old[old.design==test].set_index('node').loc[ids].copy();np.testing.assert_allclose(p.slack_ns,g['target_slack_ns'],rtol=0,atol=1e-9)
  p['candidate_slack_ns']=clock[test]-physical[test]-corr;p['physical_slack_ns']=clock[test]-physical[test];p['predicted_correction_ns']=corr;p.reset_index().to_csv(folder/'predictions.csv',index=False)
  before=int((abs(p.selected_slack_ns-p.slack_ns)<=.1).sum());after=int((abs(p.candidate_slack_ns-p.slack_ns)<=.1).sum());accepted=after>before
  if accepted:
   mask=combined.design.eq(test);combined.loc[mask,'selected_slack_ns']=combined.loc[mask,'node'].map(p.candidate_slack_ns).to_numpy()
  record=dict(design=test,train_designs=train,before_hits=before,after_hits=after,endpoints=len(p),before_pct=100*before/len(p),after_pct=100*after/len(p),accepted=accepted,checkpoint_replay='passed');write(folder/'metrics.json',record);summaries.append(record);print(json.dumps(record),flush=True)
 assert all(digest(p)==h for p,h in protected.items());unchanged=~old.design.isin([s['design'] for s in summaries if s['accepted']]);np.testing.assert_array_equal(old.loc[unchanged,'selected_slack_ns'],combined.loc[unchanged,'selected_slack_ns'])
 hits=int((abs(combined.selected_slack_ns-combined.slack_ns)<=.1).sum());combined.to_csv(OUT/'retained_candidate_predictions.csv',index=False)
 write(OUT/'summary.json',dict(folds=summaries,overall_before_hits=14105,overall_after_hits=hits,endpoints=len(old),overall_after_pct=100*hits/len(old),protected_unchanged=True,other_designs_unchanged=True));print('OVERALL RETAINED CANDIDATE:',hits,'/',len(old),100*hits/len(old),flush=True)
if __name__=='__main__':main()
