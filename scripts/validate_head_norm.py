"""Training-only dropout smoke, initialization equivalence, RNG resume and replay."""
import copy,hashlib,json,random,tempfile,time
from pathlib import Path
import joblib,numpy as np,torch
from gpu_runtime import *
from gnn_output_offset_data import load_graphs,fit_preprocessing,tensorize
from gnn_head_norm_model import EndpointGraphSAGE
from gnn_head_dropout_model import EndpointGraphSAGE as Baseline
from validate_gpu import epoch
from train_gnn_l1_leaky import learning_rate

def main():
 configure(4)
 if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
 with exclusive_job():
  graphs=load_graphs();names=sorted(set(graphs)-{'aes'});prep=fit_preprocessing(graphs,names);cpu=[tensorize(graphs[n],prep) for n in names]
  targets=torch.cat([b['target_residual'] for b in cpu]);center=targets.mean().item();scale=targets.std(unbiased=False).item();arch=dict(input_dim=cpu[0]['inputs']['x'].shape[1],constraint_dim=5,hidden_dim=64,num_layers=3)
  random.seed(42);np.random.seed(42);torch.manual_seed(42);base=Baseline(**arch).eval();torch.manual_seed(42);model=EndpointGraphSAGE(**arch).eval()
  # Map only the final head index; dropout adds no parameters.
  for k,v in base.state_dict().items():
   mapped=k.replace('head.3.','head.4.');torch.testing.assert_close(v,model.state_dict()[mapped],rtol=0,atol=0)
  torch.testing.assert_close(model.head[1].weight,torch.ones(64),rtol=0,atol=0)
  torch.testing.assert_close(model.head[1].bias,torch.zeros(64),rtol=0,atol=0)
  cpu_model=copy.deepcopy(model);cpu_opt=torch.optim.Adam(cpu_model.parameters(),lr=.001)
  for n in range(1,4):epoch(cpu_model,cpu_opt,cpu,center,scale,n)
  cpu_start=time.perf_counter()
  for n in range(4,9):epoch(cpu_model,cpu_opt,cpu,center,scale,n)
  cpu_seconds=(time.perf_counter()-cpu_start)/5
  del cpu_model,cpu_opt
  del base;model=model.cuda();opt=torch.optim.Adam(model.parameters(),lr=.001);batches=[move(b,'cuda') for b in cpu]
  for n in range(1,4):epoch(model,opt,batches,center,scale,n)
  torch.cuda.reset_peak_memory_stats();sync('cuda');start=time.perf_counter();losses=[]
  for n in range(4,9):losses.append(epoch(model,opt,batches,center,scale,n))
  sync('cuda');seconds=(time.perf_counter()-start)/5;peak=torch.cuda.max_memory_allocated();reserved=torch.cuda.max_memory_reserved()
  # Serialized stochastic resume test crosses the absolute-epoch LR boundary.
  state=dict(model=copy.deepcopy(cpu_tree(model.state_dict())),optimizer=copy.deepcopy(cpu_tree(opt.state_dict())),rng=rng_save(),epoch=100)
  with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as tmp:
   path=Path(tmp)/'resume.pt';torch.save(state,path);saved=torch.load(path,map_location='cpu',weights_only=True)
  epoch(model,opt,batches[:1],center,scale,101);expected=copy.deepcopy(cpu_tree(model.state_dict()))
  restored=EndpointGraphSAGE(**arch).cuda();restored.load_state_dict(saved['model']);ropt=torch.optim.Adam(restored.parameters(),lr=.001);ropt.load_state_dict(saved['optimizer']);rng_restore(saved['rng']);epoch(restored,ropt,batches[:1],center,scale,saved['epoch']+1)
  diff=max(float((v.cpu()-expected[k]).abs().max()) for k,v in restored.state_dict().items())
  for k,v in restored.state_dict().items():torch.testing.assert_close(v.cpu(),expected[k],rtol=1e-5,atol=1e-6)
  assert ropt.param_groups[0]['lr']==learning_rate(101)
  folder=ROOT/'outputs/head_norm_smoke';folder.mkdir(exist_ok=True);restored.eval();test=cpu[0]
  with torch.inference_mode():pred=test['slack_reference_ns']-(restored(**move(test['inputs'],'cuda')).cpu().numpy()*scale+center)
  torch.save(dict(architecture=arch,state_dict=cpu_tree(restored.state_dict()),target_center=center,target_scale=scale),folder/'model.pt');joblib.dump(prep,folder/'preprocessing.joblib')
  saved=torch.load(folder/'model.pt',map_location='cpu',weights_only=True);reloaded=EndpointGraphSAGE(**saved['architecture']);reloaded.load_state_dict(saved['state_dict']);reloaded.eval();test=tensorize(graphs[names[0]],joblib.load(folder/'preprocessing.joblib'))
  with torch.inference_mode():replay=test['slack_reference_ns']-(reloaded(**test['inputs']).numpy()*saved['target_scale']+saved['target_center'])
  np.testing.assert_allclose(pred,replay,rtol=1e-5,atol=1e-5)
  report=dict(scope='Training-only smoke/benchmark; no held-out labels, no candidate accuracy evaluation',outer_excluded='aes',training_designs=names,seed=42,initialization='shared seeded parameters exact; LayerNorm affine ones/zeros; eval intentionally differs',head_dropout_probability=.10,head_layer_norm_eps=1e-5,cpu_seconds_per_epoch=cpu_seconds,cpu_gpu_speedup=cpu_seconds/seconds,losses=losses,seconds_per_epoch=seconds,warmup_epochs=3,measured_epochs=5,estimated_39_run_training_seconds=seconds*200*39,peak_vram_bytes=peak,peak_reserved_vram_bytes=reserved,process_rss_bytes=psutil.Process().memory_info().rss,resume_test='Serialized stochastic state at synthetic schedule epoch100, continued at101; optimizer step count preserved',resume_lr=learning_rate(101),resume_max_parameter_difference=diff,cpu_replay_max_abs_ns=float(np.max(np.abs(pred-replay))),environment=environment(),source_hashes={n:hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest() for n in ['validate_head_norm.py','gnn_head_norm_model.py','gnn_head_dropout_model.py','train_gnn_head_norm_gpu.py','gpu_runtime.py','validate_gpu.py']},artifact_hashes={n:hashlib.sha256((folder/n).read_bytes()).hexdigest() for n in ['model.pt','preprocessing.joblib']})
  (folder/'validation.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps({k:report[k] for k in ['cpu_seconds_per_epoch','cpu_gpu_speedup','losses','seconds_per_epoch','estimated_39_run_training_seconds','peak_vram_bytes','resume_max_parameter_difference','cpu_replay_max_abs_ns']},indent=2),flush=True)
if __name__=='__main__':main()
