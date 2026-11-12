"""Reproduce dynamic_node focus and all-circuit summaries only after full verification."""
import hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def stats(values):return dict(mean=float(np.mean(values)),sample_std=float(np.std(values,ddof=1)))
def main():
 path=ROOT/'results/gnn_head_norm_gpu_comparison.json';content=path.read_bytes();report=json.loads(content)
 assert report['complete'] and report['independently_verified'] and report['runs']==39
 assert len(report['folds'])==39
 rows=sorted([r for r in report['folds'] if r['design']=='dynamic_node'],key=lambda r:r['seed']);assert [r['seed'] for r in rows]==[42,43,44]
 focus=dict(design='dynamic_node',scope='Complete 39-run exploratory evaluation; mean and sample SD across all three seeds, fixed ±0.1 ns accuracy',input_report_sha256=hashlib.sha256(content).hexdigest(),per_seed=[dict(seed=r['seed'],candidate={k:r[k] for k in ['mae_ns','rmse_ns','within_100ps_percent']},controlled_gpu=r['baseline'],best_cpu=r['best_cpu']) for r in rows])
 for name in ['candidate','controlled_gpu','best_cpu']:
  focus[name]={k:stats([r['candidate' if name=='candidate' else name][k] for r in focus['per_seed']]) for k in ['mae_ns','rmse_ns','within_100ps_percent']}
 cand=focus['candidate']['within_100ps_percent']['mean']
 for baseline in ['controlled_gpu','best_cpu']:
  base=focus[baseline]['within_100ps_percent']['mean'];deltas=[r['candidate']['within_100ps_percent']-r[baseline]['within_100ps_percent'] for r in focus['per_seed']]
  focus['change_vs_'+baseline]=dict(accuracy_change_pp=cand-base,relative_accuracy_change_percent=100*(cand-base)/base,paired_seed_changes_pp=deltas,paired_seed_change_sample_std=float(np.std(deltas,ddof=1)))
 focus['observed_improvement_vs_best_cpu']=focus['change_vs_best_cpu']['accuracy_change_pp']>1e-9
 focus['uncertainty']='Three reused-design seeds do not establish statistical significance or fresh-design generalization. No seeds/designs excluded; no calibration or tolerance change.'
 (ROOT/'results/gnn_head_norm_dynamic_node.json').write_text(json.dumps(focus,indent=2,allow_nan=False)+'\n',encoding='utf-8')
 perdesign=[]
 for design in sorted({r['design'] for r in report['folds']}):
  selected=[r for r in report['folds'] if r['design']==design];row=dict(circuit=design)
  for name in ['candidate','controlled_gpu','best_cpu']:
   values=[r['within_100ps_percent'] if name=='candidate' else r['baseline' if name=='controlled_gpu' else 'best_cpu']['within_100ps_percent'] for r in selected]
   row[name+'_accuracy_mean_percent']=float(np.mean(values));row[name+'_accuracy_sample_std_pp']=float(np.std(values,ddof=1))
  row['change_vs_best_cpu_pp']=row['candidate_accuracy_mean_percent']-row['best_cpu_accuracy_mean_percent'];row['change_vs_controlled_gpu_pp']=row['candidate_accuracy_mean_percent']-row['controlled_gpu_accuracy_mean_percent'];perdesign.append(row)
 pd.DataFrame(perdesign).to_csv(ROOT/'results/gnn_head_norm_circuit_accuracy.csv',index=False)
 runtime=[]
 for r in report['folds']:runtime.append(json.loads((ROOT/'results/gnn_head_norm_gpu_v1'/f'seed_{r["seed"]}'/r['design']/'metrics.json').read_text()))
 timing=dict(sum_fit_seconds=sum(r['fit_seconds'] for r in runtime),peak_vram_bytes=max(r['peak_vram_bytes'] for r in runtime),peak_reserved_vram_bytes=max(r['peak_reserved_vram_bytes'] for r in runtime),max_cpu_replay_error_ns=max(r['cpu_replay_max_abs_ns'] for r in runtime));focus['runtime']=timing
 (ROOT/'results/gnn_head_norm_dynamic_node.json').write_text(json.dumps(focus,indent=2,allow_nan=False)+'\n',encoding='utf-8')
 lines=['# Head-normalized dropout GPU evaluation','','All 39 runs completed and independently verified: 13 whole-design holdouts × seeds 42/43/44 × 200 epochs, fixed ±0.1 ns versus OpenSTA. Only additional neural change relative to head dropout: per-endpoint head LayerNorm(eps=1e-5), retaining dropout0.10. Training source commit 4000f9b79dcfe511813350f0266df340647f7544.','','## dynamic_node focus','','| Model | Mean within100ps (%) | Sample SD (points) |','|---|---:|---:|']
 for name in ['best_cpu','controlled_gpu','candidate']:lines.append('| '+name+' | '+format(focus[name]['within_100ps_percent']['mean'],'.9f')+' | '+format(focus[name]['within_100ps_percent']['sample_std'],'.9f')+' |')
 for base in ['best_cpu','controlled_gpu']:
  change=focus['change_vs_'+base];lines.append('Candidate versus '+base+': '+format(change['accuracy_change_pp'],'+.9f')+' percentage points / '+format(change['relative_accuracy_change_percent'],'+.9f')+'% relative. This is a change, not the new accuracy.')
 lines+=['','| Seed | CPU (%) | GPU control (%) | Candidate (%) |','|---|---:|---:|---:|']
 for r in focus['per_seed']:lines.append('| '+str(r['seed'])+' | '+format(r['best_cpu']['within_100ps_percent'],'.6f')+' | '+format(r['controlled_gpu']['within_100ps_percent'],'.6f')+' | '+format(r['candidate']['within_100ps_percent'],'.6f')+' |')
 lines+=['',focus['uncertainty'],'','## Overall metrics','','| Metric | Candidate mean | Sample SD |','|---|---:|---:|']
 for weight in ['pooled','macro']:
  for metric,value in report['summary'][weight].items():lines.append('| '+weight+' '+metric+' | '+format(value['mean'],'.9f')+' | '+format(value['sample_std'],'.9f')+' |')
 lines+=['','Overall pooled accuracy change versus controlled GPU: '+format(report['accuracy_change_pp'],'+.9f')+' points; versus best CPU: '+format(report['change_vs_best_cpu']['accuracy_change_pp'],'+.9f')+' points. Pooled weights every endpoint equally within a seed (19,686 endpoints); macro averages the 13 design metrics, including RMSE. Seeds are equally weighted; sample SD uses ddof=1.','','## Every circuit','','| Circuit | CPU (%) | GPU control (%) | Candidate (%) | Candidate−CPU points |','|---|---:|---:|---:|---:|']
 for r in perdesign:lines.append('| '+r['circuit']+' | '+format(r['best_cpu_accuracy_mean_percent'],'.6f')+' | '+format(r['controlled_gpu_accuracy_mean_percent'],'.6f')+' | '+format(r['candidate_accuracy_mean_percent'],'.6f')+' | '+format(r['change_vs_best_cpu_pp'],'+.6f')+' |')
 regress=[r['circuit'] for r in perdesign if r['change_vs_best_cpu_pp']<-1e-9];lines+=['','Regressions versus best CPU: '+(', '.join(regress) if regress else 'none')+'. Preserve all completed baselines and report the full tradeoff; no per-circuit model routing or tree hybrid is introduced.','','## Verification and runtime','','All 39 saved models replay on CPU; all 156 artifact hashes and training-source hashes match. Preprocessing and target normalization are independently refit from the training designs for each fold; splits exclude the held-out circuit; endpoint identities and labels align with both reference methods. All 200 epochs, exact absolute-epoch learning rates, finite predictions and reconstructed metrics pass. Held-out labels are used only for final evaluation; no held-out checkpoint selection or early stopping.','','Sum of fit times: '+format(timing['sum_fit_seconds'],'.6f')+' seconds, excluding preprocessing, final inference and verification. Peak allocated CUDA bytes '+str(timing['peak_vram_bytes'])+'; peak reserved '+str(timing['peak_reserved_vram_bytes'])+'. Maximum CPU replay error '+str(timing['max_cpu_replay_error_ns'])+' ns (frozen rtol=1e-5, atol=1e-5 ns). Numerical replay tolerance does not change the ±0.1 ns scoring threshold. CUDA scatter reductions may be nondeterministic.','','Full per-seed pooled/macro MAE/RMSE/within100ps, paired changes, per-design results, largest errors and artifact hashes: results/gnn_head_norm_gpu_comparison.json. Target details: results/gnn_head_norm_dynamic_node.json. Circuit table: results/gnn_head_norm_circuit_accuracy.csv. Reproduce with scripts/verify_head_norm.py then scripts/summarize_head_norm_focus.py. No fresh-design generalization claim; unseen confirmation remains required.']
 (ROOT/'docs/GNN_HEAD_NORM_RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8');print(json.dumps({k:focus[k] for k in ['candidate','change_vs_best_cpu','change_vs_controlled_gpu','observed_improvement_vs_best_cpu','runtime']},indent=2),flush=True)
if __name__=='__main__':main()
