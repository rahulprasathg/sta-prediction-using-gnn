"""Attribute the complete 39-run result to physical inputs and neural correction."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
def metrics(error):
    e = np.asarray(error)
    assert np.isfinite(e).all()
    return dict(mae_ns=float(np.abs(e).mean()), rmse_ns=float(np.sqrt((e**2).mean())), within_100ps_percent=float(100*(np.abs(e)<=.1).mean()))

def main():
    source = ROOT/'results/gnn_physics_gpu_comparison.json'
    report = json.loads(source.read_text())
    assert report['complete'] and report['independently_verified'] and report['runs'] == 39
    feature_path = ROOT/'data/pin_timing_v1/label_free_features.csv'
    assert hashlib.sha256(feature_path.read_bytes()).hexdigest() == '29d2f7c830b493fea64131e13dc1e2dc5e8301f6297aef342bdd555bd4be10ff'
    target_path = ROOT/'data/repaired_v1/endpoints.csv'
    assert hashlib.sha256(target_path.read_bytes()).hexdigest() == report['dataset_sha256']
    actual = pd.read_csv(target_path)[['design','node','clock_period_ns','slack_ns']]
    cache = pd.read_csv(feature_path)
    data = actual.merge(cache, on=['design','node'], validate='one_to_one')
    assert len(data) == len(actual) == len(cache) == 19686
    # Match the extractor's float32 cache interpretation and float64 reference arithmetic.
    data['predicted_slack_ns'] = data.clock_period_ns - data.pin_physical_residual_ns.astype(np.float32).astype(np.float64)
    data['error_ns'] = data.predicted_slack_ns - data.slack_ns
    pure = {name:metrics(d.error_ns) for name,d in data.groupby('design')}
    physical = dict(pooled=metrics(data.error_ns),macro={k:float(np.mean([m[k] for m in pure.values()])) for k in next(iter(pure.values()))},per_design=pure)
    data[['design','node','slack_ns','predicted_slack_ns']].to_csv(ROOT/'results/gnn_physics_only_predictions.csv',index=False)
    rows=[]
    for design in sorted(pure):
        folds=[r for r in report['folds'] if r['design']==design]
        assert sorted(r['seed'] for r in folds)==[42,43,44]
        row=dict(design=design,endpoints=folds[0]['endpoints'],physical_only_accuracy=pure[design]['within_100ps_percent'])
        for name,key in [('gnn',None),('structural_gnn','baseline'),('cpu_gnn','best_cpu')]:
            values=[r if key is None else r[key] for r in folds]
            for metric in ['within_100ps_percent','mae_ns','rmse_ns']:
                row[name+'_'+metric+'_mean']=float(np.mean([r[metric] for r in values]))
                row[name+'_'+metric+'_sample_sd']=float(np.std([r[metric] for r in values],ddof=1))
        row['change_vs_physical_only_pp']=row['gnn_within_100ps_percent_mean']-row['physical_only_accuracy']
        row['change_vs_structural_gnn_pp']=row['gnn_within_100ps_percent_mean']-row['structural_gnn_within_100ps_percent_mean']
        row['change_vs_cpu_gnn_pp']=row['gnn_within_100ps_percent_mean']-row['cpu_gnn_within_100ps_percent_mean']
        rows.append(row)
    pd.DataFrame(rows).to_csv(ROOT/'results/gnn_physics_circuit_accuracy.csv',index=False)
    runtime=[json.loads((ROOT/'results/gnn_physics_gpu_v1'/f'seed_{r["seed"]}'/r['design']/'metrics.json').read_text()) for r in report['folds']]
    timing=dict(sum_fit_seconds=sum(r['fit_seconds'] for r in runtime),peak_vram_bytes=max(r['peak_vram_bytes'] for r in runtime),peak_reserved_vram_bytes=max(r['peak_reserved_vram_bytes'] for r in runtime),max_cpu_replay_error_ns=max(r['cpu_replay_max_abs_ns'] for r in runtime))
    pooled=report['summary']['pooled']['within_100ps_percent']['mean']
    phys=physical['pooled']['within_100ps_percent']
    dynamic=next(r for r in rows if r['design']=='dynamic_node')
    result=dict(complete=True,independently_verified=True,runs=39,source_commit=runtime[0]['config']['source_commit'],input_report_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),summary=report['summary'],physical_only=physical,change_vs_physical_only=dict(accuracy_change_pp=pooled-phys,relative_accuracy_change_percent=100*(pooled-phys)/phys),change_vs_structural_gnn=dict(accuracy_change_pp=report['accuracy_change_pp'],relative_accuracy_change_percent=report['relative_accuracy_change_percent']),dynamic_node=dynamic,dynamic_node_per_seed=[r for r in report['folds'] if r['design']=='dynamic_node'],per_design=rows,runtime=timing,regressions_vs_physical_only=[r['design'] for r in rows if r['change_vs_physical_only_pp'] < -1e-9],regressions_vs_structural_gnn=[r['design'] for r in rows if r['change_vs_structural_gnn_pp'] < -1e-9],limitations='Physical inputs differ from structural controls. Neural contribution must be measured against physics alone. Published XGBoost v8 is contextual, not independently replayed here. Repeated circuits are exploratory; unseen confirmation is required.')
    (ROOT/'results/gnn_physics_summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    lines=['# Physics-assisted GNN results','','All 39 runs completed and independently verified: 13 whole-design holdouts, seeds 42/43/44, 200 epochs, fixed ±100 ps tolerance. Source '+result['source_commit']+'.','',result['limitations'],'','## Every circuit','','Accuracy is the equal-seed mean; SD is sample SD in percentage points. Physics alone is deterministic. Structural comparator is the previous head-dropout GNN.','','| Circuit | Endpoints | Structural GNN % | Physics alone % | Physics GNN mean ± SD % | Change vs physics (pp) |','|---|---:|---:|---:|---:|---:|']
    for r in rows:
        lines.append(f"| {r['design']} | {r['endpoints']} | {r['structural_gnn_within_100ps_percent_mean']:.4f} | {r['physical_only_accuracy']:.4f} | {r['gnn_within_100ps_percent_mean']:.4f} ± {r['gnn_within_100ps_percent_sample_sd']:.4f} | {r['change_vs_physical_only_pp']:+.4f} |")
    lines+=['','## Overall metrics','','| Weighting | Metric | GNN mean | Sample SD | Physics alone |','|---|---|---:|---:|---:|']
    for weight in ['pooled','macro']:
        for metric,m in report['summary'][weight].items():
            lines.append(f"| {weight} | {metric} | {m['mean']:.9f} | {m['sample_std']:.9f} | {physical[weight][metric]:.9f} |")
    lines+=['',f"Pooled change versus structural GNN: {report['accuracy_change_pp']:+.6f} percentage points ({report['relative_accuracy_change_percent']:+.6f}% relative). Versus physics alone: {pooled-phys:+.6f} points ({100*(pooled-phys)/phys:+.6f}% relative).",'','Pooled weights all 19686 endpoints equally within a seed. Macro averages 13 design metrics, including design RMSE; seeds have equal weight. Three seeds do not establish statistical significance.','','Regressions versus physics alone: '+(', '.join(result['regressions_vs_physical_only']) or 'none')+'. Regressions versus structural GNN: '+(', '.join(result['regressions_vs_structural_gnn']) or 'none')+'. No per-design routing is used.','','## Validation and reproducibility','','All saved models replay on CPU, all 156 model/preprocessing/prediction/history artifact hashes match, source hashes match, training-only preprocessing and target scaling are refit, every endpoint label/key and all 200 learning rates are checked. Perturbing held-out labels cannot alter model inputs; perturbing held-out features/labels cannot alter training scalers or targets. No held-out calibration, checkpoint selection, early stopping, tree prediction or tolerance widening.','','Training time summed across 39 runs: '+str(timing['sum_fit_seconds'])+' seconds. Peak CUDA allocation: '+str(timing['peak_vram_bytes'])+' bytes; reserved '+str(timing['peak_reserved_vram_bytes'])+'. Maximum saved-model CPU replay difference: '+str(timing['max_cpu_replay_error_ns'])+' ns. Fit time excludes preprocessing/final inference/verification. Matched smoke CPU/GPU speedup: 5.6425x; see outputs/physics_smoke/validation.json. CUDA scatter reductions may be nondeterministic.','','Run scripts/verify_physics.py with --results results/gnn_physics_gpu_v1 --report results/gnn_physics_gpu_comparison.json, then scripts/summarize_physics.py. Inference: scripts/infer_physics.py --model-dir results/gnn_physics_gpu_v1/seed_42/dynamic_node --design dynamic_node --device cpu. Expected output is outputs/physics_inference_example.json. See configs/gnn_physics_gpu_v1.json, docs/GNN_PHYSICS_EXPERIMENT.md and outputs/gnn_physics_manifest.json. Full per-seed metrics, paired changes and largest errors are in results/gnn_physics_gpu_comparison.json. Previous models and failed experiments are preserved.']
    (ROOT/'docs/GNN_PHYSICS_RESULTS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['summary','change_vs_physical_only','change_vs_structural_gnn','dynamic_node','runtime']},indent=2))

if __name__=='__main__':main()
