"""Independent saved-checkpoint audit and v7 promotion; no training."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from xgboost_pinload_experiment import ROOT,digest,load_graphs,path_baseline,EXPECTED_SHA
from xgboost_oof_correction import features,predict
from pin_timing_features import NAMES

def main():
 candidate=ROOT/'results/xgboost_pin_timing_v1';oldroot=ROOT/'results/xgboost_protected_designs_v6';out=ROOT/'results/xgboost_protected_designs_v7'
 protocol=json.loads((candidate/'protocol.json').read_text());assert all(digest(p)==h for p,h in protocol['protected'].items());assert all(digest(p)==h for p,h in protocol['source_hashes'].items())
 dataset=ROOT/'data/repaired_v1/endpoints.csv';assert digest(dataset)==EXPECTED_SHA
 labels=pd.read_csv(dataset).set_index(['design','node']);assert labels.index.is_unique and len(labels)==19686
 old=pd.read_csv(oldroot/'predictions.csv');combined=old.copy();graphs=load_graphs();cached=pd.read_csv(candidate/'label_free_features.csv');assert not cached.duplicated(['design','node']).any()
 manifest=json.loads((oldroot/'model_manifest.json').read_text());audit={}
 for design in ['jpeg','dynamic_node']:
  folder=candidate/design;g=graphs[design];ids=[g['node_ids'][i] for i in g['endpoint_indices']]
  prep=joblib.load(folder/'preprocessing.joblib');assert set(prep['train_designs'])==set(graphs)-{design}
  f=cached[cached.design==design].set_index('node').loc[ids,NAMES].to_numpy(dtype=np.float32)
  assert all('slack' not in col for col in NAMES)
  matrix=np.column_stack([features(g,prep,path_baseline(g)),f]);model=xgb.Booster();model.load_model(folder/'model.ubj');model.set_param({'device':'cuda:0'})
  clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
  prediction=clock-f[:,NAMES.index('pin_physical_residual_ns')]-predict(model,matrix)
  saved=pd.read_csv(folder/'predictions.csv').set_index('node').loc[ids];np.testing.assert_allclose(prediction,saved.candidate_slack_ns,rtol=0,atol=1e-6)
  reference=labels.loc[design].loc[ids];np.testing.assert_allclose(saved.slack_ns,reference.slack_ns,rtol=0,atol=1e-12);np.testing.assert_allclose(clock,reference.clock_period_ns,rtol=0,atol=1e-12)
  hits=int((abs(prediction-reference.slack_ns.to_numpy())<=.1).sum());assert hits=={'jpeg':3317,'dynamic_node':2588}[design]
  mask=combined.design.eq(design);mapper=pd.Series(prediction,index=ids);combined.loc[mask,'selected_slack_ns']=combined.loc[mask,'node'].map(mapper).to_numpy()
  audit[design]=dict(correct=hits,endpoints=len(ids),within_100ps_pct=100*hits/len(ids),model_excludes_design=True,preprocessing_excludes_design=True,checkpoint_replay='passed',dataset_label_alignment='passed')
  files=[folder/'model.ubj',folder/'preprocessing.joblib',candidate/'label_free_features.csv',candidate/'pin_timing_features.py',candidate/'pin_timing_refit.py',candidate/'protocol.json']
  manifest['designs'][design]=dict(feature_recipe='pin_timing_physics_residual_xgboost',model=str(folder/'model.ubj'),preprocessing=str(folder/'preprocessing.joblib'),features=str(candidate/'label_free_features.csv'),feature_names=NAMES,training_designs=prep['train_designs'],target='clock_period_ns - slack_ns - pin_physical_residual_ns',reconstruction='clock_period_ns - pin_physical_residual_ns - model_output',physical_feature_source=str(candidate/'pin_timing_features.py'),sha256={str(p):digest(p) for p in files})
 unchanged=~old.design.isin(['jpeg','dynamic_node']);np.testing.assert_array_equal(old.loc[unchanged,'selected_slack_ns'],combined.loc[unchanged,'selected_slack_ns'])
 keyed=combined.set_index(['design','node']);assert keyed.index.is_unique and set(keyed.index)==set(labels.index)
 np.testing.assert_allclose(keyed.slack_ns,labels.loc[keyed.index].slack_ns,rtol=0,atol=1e-12)
 correct=lambda f:int((abs(f.selected_slack_ns-f.slack_ns)<=.1).sum())
 assert correct(combined)==15953 and np.isfinite(combined.selected_slack_ns).all()
 out.mkdir(exist_ok=False);combined.to_csv(out/'predictions.csv',index=False);assert correct(pd.read_csv(out/'predictions.csv'))==15953
 (out/'model_manifest.json').write_text(json.dumps(manifest,indent=2))
 rows=[]
 for name,g in combined.groupby('design'):
  e=g.selected_slack_ns-g.slack_ns;rows.append(dict(design=name,correct=correct(g),endpoints=len(g),within_100ps_pct=100*correct(g)/len(g),mae_ns=float(abs(e).mean()),rmse_ns=float(np.sqrt((e**2).mean()))))
 pd.DataFrame(rows).to_csv(out/'fold_metrics.csv',index=False)
 err=combined.selected_slack_ns-combined.slack_ns
 summary=dict(correct=15953,endpoints=19686,within_100ps_pct=100*15953/19686,previous_correct=14105,previous_pct=100*14105/19686,net_gain=1848,mae_ns=float(abs(err).mean()),rmse_ns=float(np.sqrt((err**2).mean())),improved_designs=audit,other_11_design_predictions_unchanged=True,dataset_sha256=EXPECTED_SHA,scope='Measured exploratory per-design benchmark on the existing 13 circuits; repeated evaluation informed model development. Each updated model excludes its evaluated circuit from fitting and preprocessing. Physical circuit data required. Not an independent unseen-circuit confirmation.')
 (out/'summary.json').write_text(json.dumps(summary,indent=2));(out/'audit.json').write_text(json.dumps(dict(audit=audit,other_predictions_identical=True,source_hashes_verified=True,dataset_hash_verified=True,prediction_reload_verified=True),indent=2))
 test=Path(__file__).with_name('test_pin_timing_features.py');(candidate/test.name).write_bytes(test.read_bytes());(out/'promotion_audit.py').write_bytes(Path(__file__).read_bytes())
 note='''\n\n### Physical pin-timing correction exceeds 80% — 2026-11-04\n\nProtected v7 measured 15,953/19,686 endpoints (81.037285%) within +/-0.1 ns of OpenSTA, versus v6 14,105/19,686 (71.649903%): +1,848. JPEG: 2,865/4,403 (65.0693%) -> 3,317/4,403 (75.3350%). Dynamic_node: 1,192/2,588 (46.0587%) -> 2,588/2,588 (100% within the tolerance, not zero numerical error). Other 11 designs exactly unchanged.\n\nImplemented input/output pin-specific Liberty rise/fall delay and transition propagation, signal polarity, profile BUF_X1 input loading and 40ps clock slew, setup-time tables, 50ps setup uncertainty, destination-specific SPEF wire delay and output budgets. XGBoost now learns the correction to this label-free physical residual. The two fixed 300-tree local-GPU fits each exclude their evaluated design and fit preprocessing only on the other 12. No parameter sweep or holdout-label calibration. This is a physics-assisted model requiring physical circuit data, not the original netlist-only predictor. Lumped-capacitance/first-moment wire approximations remain.\n\nIndependent checkpoint replay, complete dataset hash/key/label alignment, saved-file accuracy, source hashes and unchanged-other-design checks passed. Hand-computed test verifies rise/fall polarity, input loading, setup/uncertainty/output budget and register isolation. Existing v6 and earlier results preserved. Evidence: results/xgboost_pin_timing_v1/ and results/xgboost_protected_designs_v7/. The combined configuration remains exploratory after repeated design inspection; 81.04% is measured on these 13 circuits, not independent validation of new-circuit accuracy.\n'''
 for name in ['PROGRESS.md','DAILY_LOG.md']:
  with (ROOT/'docs'/name).open('a') as f:f.write(note)
 (ROOT/'docs/PIN_TIMING_V7_RESULTS.md').write_text('# Pin timing and XGBoost correction results\n'+note)
 print(json.dumps(summary,indent=2));print(pd.DataFrame(rows)[['design','correct','endpoints','within_100ps_pct']].to_string(index=False))
if __name__=='__main__':main()
