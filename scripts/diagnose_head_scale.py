"""Fixed internal design split drawn exclusively from dynamic_node-fold training designs."""
import hashlib,json,random,time
from pathlib import Path
import joblib,numpy as np,torch
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from gnn_data import EXPECTED_SHA,SCHEMA_KEYS
from gnn_output_offset_data import load_graphs,tensorize
from gnn_path_data import path_features
from gnn_head_dropout_model import EndpointGraphSAGE
from gpu_runtime import ROOT,configure,exclusive_job,move,sync,environment,cpu_tree
from validate_gpu import epoch
from train_gnn_l1_leaky import score

def fit_internal(graphs,names):
 # Same preprocessing operations as the outer-fold recipe, generalized only for
 # this 10-design internal diagnostic. No outer test labels or validation fit.
 training=[graphs[n] for n in sorted(names)]
 categories=np.concatenate([np.asarray(g['node_categories'],dtype=object) for g in training])
 numeric=np.concatenate([np.asarray(g['node_numeric'],dtype=np.float64) for g in training])
 constraints=np.concatenate([np.asarray(g['endpoint_constraints'],dtype=np.float64) for g in training])
 return dict(train_designs=sorted(names),dataset_sha256=EXPECTED_SHA,schema={k:training[0][k] for k in SCHEMA_KEYS},categories=OneHotEncoder(handle_unknown='ignore',sparse_output=False).fit(categories),numeric=StandardScaler().fit(numeric),constraints=StandardScaler().fit(constraints),path_scaler=StandardScaler().fit(np.concatenate([path_features(g) for g in training])))

def main():
 configure(4)
 if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
 with exclusive_job():
  graphs=load_graphs();outer='dynamic_node';del graphs[outer]
  # Lexicographic first/last training designs; selected before reading outcomes.
  available=sorted(graphs);validation=[available[0],available[-1]];training=sorted(set(available)-set(validation))
  assert len(training)==10 and len(validation)==2 and outer not in graphs
  prep=fit_internal(graphs,training);cpu=[tensorize(graphs[n],prep) for n in training];targets=torch.cat([b['target_residual'] for b in cpu]);center=targets.mean().item();scale=targets.std(unbiased=False).item()
  arch=dict(input_dim=cpu[0]['inputs']['x'].shape[1],constraint_dim=5,hidden_dim=64,num_layers=3)
  random.seed(42);np.random.seed(42);torch.manual_seed(42);model=EndpointGraphSAGE(**arch).cuda();opt=torch.optim.Adam(model.parameters(),lr=.001);batches=[move(b,'cuda') for b in cpu]
  history=[];torch.cuda.reset_peak_memory_stats();sync('cuda');start=time.perf_counter()
  for number in range(1,201):
   loss=epoch(model,opt,batches,center,scale,number);history.append(dict(epoch=number,standardized_train_mae=loss))
  sync('cuda');fit_seconds=time.perf_counter()-start;model.eval();rows=[];captured=[];norms_by_role={'train':[],'internal_validation':[]}
  hook=model.head[0].register_forward_hook(lambda module,args,out:captured.append(out.detach().norm(dim=1).cpu().numpy()))
  for name in available:
   test=tensorize(graphs[name],prep)
   with torch.inference_mode():pred=test['slack_reference_ns']-(model(**move(test['inputs'],'cuda')).cpu().numpy()*scale+center)
   norms=captured[-1];role='train' if name in training else 'internal_validation';norms_by_role[role].extend(norms.tolist())
   rows.append(dict(design=name,role=role,head_preactivation_norm_median=float(np.median(norms)),head_preactivation_norm_p95=float(np.percentile(norms,95)),head_preactivation_norm_max=float(np.max(norms)),**score(test['slack_ns'],pred)))
  hook.remove()
  report=dict(head_norms={role:dict(median=float(np.median(values)),p95=float(np.percentile(values,95)),max=float(np.max(values))) for role,values in norms_by_role.items()},internal_validation_fraction_above_train_norm_p95=float(np.mean(np.array(norms_by_role['internal_validation'])>np.percentile(norms_by_role['train'],95))),scope='Training-only diagnostic for the dynamic_node outer fold. dynamic_node excluded completely; not a 39-run evaluation or overall accuracy.',outer_excluded=outer,training_designs=training,internal_validation_designs=validation,selection='Lexicographic first/last among the 12 dynamic_node-fold training designs, fixed before outcomes',seed=42,epochs=200,architecture=arch,target_center=center,target_scale=scale,fit_seconds=fit_seconds,peak_vram_bytes=torch.cuda.max_memory_allocated(),peak_reserved_vram_bytes=torch.cuda.max_memory_reserved(),environment=environment(),per_design=rows,history=history,source_hashes={n:hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest() for n in ['diagnose_head_scale.py','validate_gpu.py','gpu_runtime.py','gnn_leaky_model.py','gnn_head_dropout_model.py','gnn_data.py','gnn_path_data.py','gnn_output_offset_data.py']})
  for role in ['train','internal_validation']:
   subset=[r for r in rows if r['role']==role];count=sum(r['endpoints'] for r in subset)
   report[role]=dict(endpoints=count,pooled_mae_ns=sum(r['mae_ns']*r['endpoints'] for r in subset)/count,macro_mae_ns=float(np.mean([r['mae_ns'] for r in subset])),within_100ps_percent=sum(r['within_100ps_percent']*r['endpoints'] for r in subset)/count)
  folder=ROOT/'outputs/dynamic_head_scale_diagnostic';folder.mkdir(exist_ok=True)
  torch.save(dict(architecture=arch,state_dict=cpu_tree(model.state_dict()),target_center=center,target_scale=scale),folder/'internal_model.pt');joblib.dump(prep,folder/'internal_preprocessing.joblib')
  report['artifact_hashes']={n:hashlib.sha256((folder/n).read_bytes()).hexdigest() for n in ['internal_model.pt','internal_preprocessing.joblib']}
  (folder/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps({k:report[k] for k in ['outer_excluded','training_designs','internal_validation_designs','train','internal_validation','fit_seconds','head_norms','internal_validation_fraction_above_train_norm_p95']},indent=2),flush=True)
if __name__=='__main__':main()
