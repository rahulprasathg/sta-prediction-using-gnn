"""Independent complete-evaluation verification, CPU replay and metrics reconstruction."""
import argparse,hashlib,json,statistics
from pathlib import Path
import joblib,numpy as np,pandas as pd,torch
from gnn_physics_data import FEATURE_SHA,EXPECTED_SHA,load_graphs,fit_preprocessing,tensorize
from gnn_head_dropout_model import EndpointGraphSAGE
from gpu_runtime import exclusive_job
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metrics(e):
 e=np.asarray(e);assert len(e) and np.isfinite(e).all()
 return dict(mae_ns=float(np.abs(e).mean()),rmse_ns=float(np.sqrt(np.mean(e**2))),within_100ps_percent=float(100*np.mean(np.abs(e)<=.1)))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--results',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();a.results=a.results.resolve();torch.set_num_threads(4)
 with exclusive_job():
  graphs=load_graphs();rows=[];perseed=[];baseline_seed=[];cpu_seed=[];artifact_entries=[];worst=[]
  for seed in [42,43,44]:
   errors=[];base_errors=[];cpu_errors=[];fold_metrics=[];base_metrics=[];cpu_metrics=[]
   for design in sorted(graphs):
    folder=a.results/f'seed_{seed}'/design;report=json.loads((folder/'metrics.json').read_text());config=report['config']
    assert config['design']==design and config['seed']==seed and config['epochs']==200 and config['dataset_sha256']==EXPECTED_SHA and config['physical_feature_sha256']==FEATURE_SHA
    names=sorted(set(graphs)-{design});assert config['train_designs']==names
    for name,digest in config['source_hashes'].items():assert sha(ROOT/'scripts'/name)==digest,(name,'source mismatch')
    assert set(report['artifact_hashes'])=={'model.pt','preprocessing.joblib','predictions.csv','training_history.csv'}
    for name,digest in report['artifact_hashes'].items():
     p=folder/name;assert sha(p)==digest;artifact_entries.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=digest,bytes=p.stat().st_size))
    data=pd.read_csv(folder/'predictions.csv');assert not data.duplicated(['design','node']).any();assert set(data.design)=={design}
    prep=joblib.load(folder/'preprocessing.joblib');assert prep['train_designs']==names
    # Independently refit training-only preprocessing and compare serialized outputs.
    test=tensorize(graphs[design],prep);refit=tensorize(graphs[design],fit_preprocessing(graphs,names))
    for k in test['inputs']:torch.testing.assert_close(test['inputs'][k],refit['inputs'][k],rtol=0,atol=0)
    assert data.node.tolist()==test['endpoint_names'];np.testing.assert_allclose(data.slack_ns,test['slack_ns'],rtol=0,atol=1e-9)
    saved=torch.load(folder/'model.pt',map_location='cpu',weights_only=True)
    training_targets=[]
    for name in names:
     graph=graphs[name];constraints=np.asarray(graph['endpoint_constraints'],dtype=np.float64);cn=graph['constraint_names']
     residual=constraints[:,cn.index('clock_period_ns')]-np.asarray(graph['pin_timing_features'][:,6],dtype=np.float64)-np.asarray(graph['target_slack_ns'],dtype=np.float64)
     training_targets.append(torch.tensor(residual,dtype=torch.float32))
    target=torch.cat(training_targets)
    assert saved['target_center']==target.mean().item() and saved['target_scale']==target.std(unbiased=False).item()
    model=EndpointGraphSAGE(**saved['architecture']);model.load_state_dict(saved['state_dict']);model.eval()
    with torch.inference_mode():pred=test['slack_reference_ns']-(model(**test['inputs']).numpy()*saved['target_scale']+saved['target_center'])
    np.testing.assert_allclose(pred,data.predicted_slack_ns,rtol=1e-5,atol=1e-5)
    h=pd.read_csv(folder/'training_history.csv');assert h.epoch.tolist()==list(range(1,201));assert np.isfinite(h.select_dtypes('number')).all().all()
    from train_gnn_l1_leaky import learning_rate
    np.testing.assert_allclose(h.learning_rate,[learning_rate(i) for i in range(1,201)],rtol=1e-12,atol=1e-15)
    e=(data.predicted_slack_ns-data.slack_ns).to_numpy();m=metrics(e)
    for k,v in m.items():assert abs(v-report['metrics'][k])<1e-9
    base=pd.read_csv(ROOT/'results/gnn_head_dropout_gpu_v1'/f'seed_{seed}'/design/'predictions.csv').set_index(['design','node'])
    indexed=data.set_index(['design','node']);assert set(base.index)==set(indexed.index);base=base.loc[indexed.index];np.testing.assert_allclose(base.slack_ns,data.slack_ns,rtol=0,atol=1e-9)
    be=(base.predicted_slack_ns-base.slack_ns).to_numpy();bm=metrics(be)
    cpu=pd.read_csv(ROOT/'results/gnn_l1_leaky_v1'/f'seed_{seed}'/design/'predictions.csv').set_index(['design','node'])
    assert cpu.index.is_unique and set(cpu.index)==set(indexed.index);cpu=cpu.loc[indexed.index];np.testing.assert_allclose(cpu.slack_ns,data.slack_ns,rtol=0,atol=1e-9)
    ce=(cpu.predicted_slack_ns-cpu.slack_ns).to_numpy();cm=metrics(ce);cpu_errors.extend(ce);cpu_metrics.append(cm)
    rows.append(dict(seed=seed,design=design,endpoints=len(e),**m,baseline=bm,best_cpu=cm,accuracy_change_pp=m['within_100ps_percent']-bm['within_100ps_percent'],accuracy_change_vs_best_cpu_pp=m['within_100ps_percent']-cm['within_100ps_percent']))
    errors.extend(e);base_errors.extend(be);fold_metrics.append(m);base_metrics.append(bm)
    for i in np.argsort(np.abs(e))[-30:]:worst.append(dict(seed=seed,design=design,node=data.node.iloc[i],error_ns=float(e[i]),actual_ns=float(data.slack_ns.iloc[i]),predicted_ns=float(data.predicted_slack_ns.iloc[i])))
    print('VERIFIED '+str(seed)+'/'+design,flush=True)
   for collection,errs,fms in [(perseed,errors,fold_metrics),(baseline_seed,base_errors,base_metrics),(cpu_seed,cpu_errors,cpu_metrics)]:
    collection.append(dict(seed=seed,pooled=metrics(errs),macro={k:float(np.mean([m[k] for m in fms])) for k in fms[0]}))
  summary={weight:{k:dict(mean=float(np.mean([r[weight][k] for r in perseed])),sample_std=float(np.std([r[weight][k] for r in perseed],ddof=1))) for k in perseed[0][weight]} for weight in ['pooled','macro']}
  deltas=[r['pooled']['within_100ps_percent']-b['pooled']['within_100ps_percent'] for r,b in zip(perseed,baseline_seed)];bm=np.mean([b['pooled']['within_100ps_percent'] for b in baseline_seed]);delta=float(np.mean(deltas))
  cpu_deltas=[r['pooled']['within_100ps_percent']-b['pooled']['within_100ps_percent'] for r,b in zip(perseed,cpu_seed)];cpu_mean=float(np.mean([b['pooled']['within_100ps_percent'] for b in cpu_seed]));cpu_delta=float(np.mean(cpu_deltas))
  perdesign=[dict(design=d,mean_accuracy=float(np.mean([r['within_100ps_percent'] for r in rows if r['design']==d])),mean_change_pp=float(np.mean([r['accuracy_change_pp'] for r in rows if r['design']==d]))) for d in graphs]
  result=dict(baseline_definition='Structural head-dropout GNN; physical inputs differ. Best CPU also compared separately',best_cpu_baseline_per_seed=cpu_seed,change_vs_best_cpu=dict(accuracy_change_pp=cpu_delta,relative_accuracy_change_percent=100*cpu_delta/cpu_mean,paired_seed_changes_pp=cpu_deltas,paired_seed_change_sample_sd=float(np.std(cpu_deltas,ddof=1))),complete=True,independently_verified=True,runs=len(rows),dataset_sha256=EXPECTED_SHA,weighting='Pooled: equal weight per endpoint within each seed. Macro: arithmetic mean of each design metric, including design RMSE. Across seeds: equal weights; sample SD uses ddof=1.',per_seed=perseed,summary=summary,baseline_per_seed=baseline_seed,accuracy_change_pp=delta,relative_accuracy_change_percent=100*delta/bm,paired_seed_changes_pp=deltas,paired_seed_change_sample_sd=float(np.std(deltas,ddof=1)),per_design=perdesign,regressions=[r for r in perdesign if r['mean_change_pp']<-1e-9],worst_errors=sorted(worst,key=lambda r:abs(r['error_ns']),reverse=True)[:30],folds=rows,artifacts=artifact_entries,limitations='Exploratory repeated holdouts. Three seeds do not establish statistical significance; reserve unseen designs for final confirmation.')
  a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print('ALL 39 INDEPENDENTLY VERIFIED',flush=True)
if __name__=='__main__':main()
