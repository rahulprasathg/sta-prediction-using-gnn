"""Smoke, portable inference, exact resume and synchronized full-graph timings."""
import argparse, copy, json, tempfile, time, statistics
from pathlib import Path
import joblib, numpy as np, pandas as pd, torch
from gpu_runtime import *
from train_gnn_l1_leaky import learning_rate
from gnn_output_offset_data import load_graphs, fit_preprocessing, tensorize
from gnn_leaky_model import EndpointGraphSAGE

def epoch(model,opt,batches,center,scale,number):
    model.train();opt.zero_grad(set_to_none=True)
    for group in opt.param_groups: group['lr']=learning_rate(number)
    count=sum(len(b['target_residual']) for b in batches); total=0.
    for b in batches:
        loss=(model(**b['inputs'])-(b['target_residual']-center)/scale).abs().sum()/count
        if not torch.isfinite(loss): raise ValueError('Nonfinite loss')
        loss.backward();total+=loss.item()
    if not all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()): raise ValueError('Nonfinite gradient')
    opt.step();return total

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    configure(4)
    if not torch.cuda.is_available(): raise RuntimeError('CUDA unavailable')
    with exclusive_job():
        try:
            with exclusive_job(): raise AssertionError('Overlapping lock accepted')
        except RuntimeError as error:
            assert 'lock' in str(error)
        graphs=load_graphs(); names=sorted(set(graphs)-{'gcd'})
        prep=fit_preprocessing(graphs,names); cpu=[tensorize(graphs[n],prep) for n in names]
        targets=torch.cat([b['target_residual'] for b in cpu]); center=targets.mean().item();scale=targets.std(unbiased=False).item()
        arch=dict(input_dim=cpu[0]['inputs']['x'].shape[1],constraint_dim=5,hidden_dim=64,num_layers=3)
        timings=[]
        for device,threads in [('cpu',1),('cpu',2),('cpu',4),('cuda',1),('cuda',4)]:
            torch.set_num_threads(threads); torch.manual_seed(42)
            batches=[move(b,device) for b in cpu];model=EndpointGraphSAGE(**arch).to(device);opt=torch.optim.Adam(model.parameters(),lr=.001)
            for i in range(1,4): epoch(model,opt,batches,center,scale,i)
            if device=='cuda': torch.cuda.reset_peak_memory_stats()
            sync(device);start=time.perf_counter();losses=[]
            for i in range(4,9): losses.append(epoch(model,opt,batches,center,scale,i))
            sync(device);duration=(time.perf_counter()-start)/5
            row=dict(device=device,threads=threads,warmup_epochs=3,measured_epochs=5,seconds_per_epoch=duration,losses=losses,peak_vram_bytes=torch.cuda.max_memory_allocated() if device=='cuda' else 0,peak_reserved_vram_bytes=torch.cuda.max_memory_reserved() if device=='cuda' else 0,process_rss_bytes=psutil.Process().memory_info().rss)
            timings.append(row);print(json.dumps(row),flush=True)
            del batches,model,opt
            if device=='cuda':torch.cuda.empty_cache()
        # Resume test at the LR schedule boundary, using one training graph.
        batches=[move(cpu[0],'cuda')];torch.manual_seed(42)
        model=EndpointGraphSAGE(**arch).cuda();opt=torch.optim.Adam(model.parameters(),lr=.001)
        epoch(model,opt,batches,center,scale,100)
        state=dict(model=copy.deepcopy(cpu_tree(model.state_dict())),optimizer=copy.deepcopy(cpu_tree(opt.state_dict())),rng=rng_save(),epoch=100)
        with tempfile.TemporaryDirectory(dir=ROOT/'outputs') as tmp:
            path=Path(tmp)/'resume.pt';torch.save(state,path);saved=torch.load(path,map_location='cpu',weights_only=True)
        epoch(model,opt,batches,center,scale,101);expected=copy.deepcopy(cpu_tree(model.state_dict()))
        restored=EndpointGraphSAGE(**arch).cuda();restored.load_state_dict(saved['model']);ropt=torch.optim.Adam(restored.parameters(),lr=.001);ropt.load_state_dict(saved['optimizer']);rng_restore(saved['rng'])
        epoch(restored,ropt,batches,center,scale,saved['epoch']+1)
        differences={k:float((v.cpu()-expected[k]).abs().max()) for k,v in restored.state_dict().items()}
        for k,v in restored.state_dict().items():torch.testing.assert_close(v.cpu(),expected[k],rtol=1e-5,atol=1e-6)
        assert ropt.param_groups[0]['lr']==learning_rate(101)
        # Replay a completed CPU artifact with actual CPU and CUDA execution.
        folder=ROOT/'results/gnn_l1_leaky_v1/seed_42/gcd';saved=torch.load(folder/'model.pt',map_location='cpu',weights_only=True)
        test=tensorize(graphs['gcd'],joblib.load(folder/'preprocessing.joblib'))
        recorded=pd.read_csv(folder/'predictions.csv')
        assert recorded.node.tolist()==test['endpoint_names'];np.testing.assert_allclose(recorded.slack_ns,test['slack_ns'],rtol=0,atol=1e-9)
        replay={}
        for device in ['cpu','cuda']:
            model=EndpointGraphSAGE(**saved['architecture']).to(device);model.load_state_dict(saved['state_dict']);model.eval()
            with torch.inference_mode():pred=test['slack_reference_ns']-(model(**move(test['inputs'],device)).cpu().numpy()*saved['target_scale']+saved['target_center'])
            np.testing.assert_allclose(pred,recorded.predicted_slack_ns,rtol=1e-5,atol=1e-5)
            replay[device]=dict(max_abs_error_ns=float(np.max(np.abs(pred-recorded.predicted_slack_ns))),prediction=pred[:3].tolist(),nodes=test['endpoint_names'][:3])
        bestcpu=min((r for r in timings if r['device']=='cpu'),key=lambda r:r['seconds_per_epoch']);bestgpu=next(r for r in timings if r['device']=='cuda' and r['threads']==4)
        report=dict(environment=environment(),timings=timings,cpu_gpu_speedup=bestcpu['seconds_per_epoch']/bestgpu['seconds_per_epoch'],four_thread_cpu_gpu_speedup=next(r['seconds_per_epoch'] for r in timings if r['device']=='cpu' and r['threads']==4)/bestgpu['seconds_per_epoch'],estimated_39_run_training_seconds=bestgpu['seconds_per_epoch']*200*39,estimate_scope='12 training designs excluding tiny gcd; training-only estimate, preprocessing, checkpoints and verification add overhead.',resume_max_parameter_difference=max(differences.values()),resume_lr=learning_rate(101),portable_cpu_artifact_replay=replay,selected_threads=4,thread_selection_reason='Keep the CPU recipe four-thread target reductions unchanged for the controlled baseline; measurements for one-thread CUDA are recorded separately.')
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print('VALIDATED '+str(a.output),flush=True)
if __name__=='__main__':main()
