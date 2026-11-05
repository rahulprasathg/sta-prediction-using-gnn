"""Audit-gated JPEG feature correction; no diagnostic values enter fitting."""
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from spef_elmore import read_elmore,tests
from elmore_launch_features import extract,NAMES
from jpeg_liberty_candidate import read_tables
from xgboost_pinload_experiment import ROOT,LIB,digest,load_graphs,fit_preprocessing,path_baseline,read_liberty,propagate,score
from xgboost_physical_features import prepare,read_spef
from xgboost_oof_correction import features,predict,BASE

OUT=ROOT/'results/xgboost_jpeg_elmore_v1'


def write(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False))


def spef_pin(point):
    return point['pin'].rsplit('/',1)[0]+':'+point['pin'].rsplit('/',1)[1] if point.get('instance') else point['pin']


def main():
    start=perf_counter();assert not OUT.exists();assert torch.cuda.is_available();torch.set_num_threads(4);tests()
    graphs=load_graphs();names=sorted(graphs);train=sorted(set(names)-{'jpeg'})
    sources=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text())
    lib=read_liberty(LIB);tables=read_tables();physical,provenance=prepare(graphs)
    old_diagnostics=pd.read_csv(ROOT/'results/path_proxy_audit_v1/DIAGNOSTIC_ONLY_endpoints.csv').set_index(['design','node'])
    protected={str(p):digest(p) for dirname in ('xgboost_protected_designs_v4','xgboost_pinload_v1','xgboost_physical_full_v1','xgboost_aes_launch_v1') for p in (ROOT/'results'/dirname).rglob('*') if p.is_file()}
    extra={};paths={};diagnostics=[];feature_frames=[];coverage={}
    OUT.mkdir()
    write(OUT/'protocol.json',dict(test_design='jpeg',train_designs=train,params=BASE,
        sources=provenance,protected_hashes=protected,
        correction='Replace lumped total-R times total-C wire proxy with max-sink grounded RC-tree Elmore, including Liberty input-pin caps and fixed profile output load. Correct both physical path/cone RC columns and launch delay columns.',
        gate='Before fitting, median absolute same-path wire error must decrease by at least 50% on both JPEG and the other 12 designs. This is feature-development diagnosis, not accuracy validation.',
        limitations='Max sink per source remains a bound; fixed slew and max cell arcs remain. Diagnostic STA quantities used only to audit the feature correction, never in predictor inputs. Exploratory previously inspected JPEG.',
        source_hashes={p.name:digest(p) for p in [Path(__file__),Path(__file__).with_name('spef_elmore.py'),Path(__file__).with_name('elmore_launch_features.py')]}))
    for n,full in graphs.items():
        rec=sources['designs'][n];net=Path(rec['sources']['netlist']);sp=Path(provenance['sources'][n]['spef'])
        assert digest(net)==rec['sha256']['netlist']
        maximum,sinks,coverage[n]=read_elmore(sp,lib)
        g={k:full[k] for k in ('node_ids','edges','register_indices','endpoint_indices')}
        idx={v:i for i,v in enumerate(g['node_ids'])};wire=np.zeros(len(idx))
        for driver,value in maximum.items():
            if ':' in driver:
                cell=driver.rsplit(':',1)[0]
                if cell in idx:wire[idx[cell]]=max(wire[idx[cell]],value)
        physical[n][:,5]=propagate(g,wire[:,None])[g['endpoint_indices'],0]
        physical[n][:,7]=propagate(g,wire[:,None],maximum=True)[g['endpoint_indices'],0]
        constraints=pd.read_csv(ROOT/'data/repaired_v1'/n/'constraint_features.csv').set_index('node')
        extra[n]=extract(n,g,net.read_text(),(ROOT/'designs'/n/'constraint.sdc').read_text(),constraints,lib,tables,read_spef(sp),wire)
        paths[n]=path_baseline(full)
        f=pd.DataFrame(np.column_stack([physical[n],extra[n]]),columns=provenance['feature_names']+NAMES)
        f.insert(0,'node',[g['node_ids'][i] for i in g['endpoint_indices']]);f.insert(0,'design',n);feature_frames.append(f)
        checkpath=Path(rec['sources']['checks']);assert digest(checkpath)==rec['sha256']['checks']
        for c in json.loads(checkpath.read_text())['checks']:
            if c.get('path_type')!='max':continue
            if c['type']=='output_delay':ep='port:'+c['endpoint']
            elif c['type']=='check' and c['endpoint'].endswith('/D'):ep=c['endpoint'].rsplit('/',1)[0]
            else:continue
            if (n,ep) not in old_diagnostics.index:continue
            old=old_diagnostics.loc[(n,ep)];exact_proxy=0.;max_proxy=0.;seen=set()
            for a,b in zip(c['source_path'],c['source_path'][1:]):
                if a.get('instance') and a.get('instance')==b.get('instance'):continue
                key=(spef_pin(a),spef_pin(b));assert key in sinks,(n,key)
                exact_proxy+=sinks[key]
                if a.get('instance') and a['instance'] not in seen:
                    max_proxy+=wire[idx[a['instance']]];seen.add(a['instance'])
            diagnostics.append(dict(design=n,node=ep,actual_wire_ns=old.actual_wire_ns,
                old_error_ns=old.wire_proxy_error_ns,new_max_error_ns=max_proxy-old.actual_wire_ns,
                new_exact_sink_error_ns=exact_proxy-old.actual_wire_ns))
        print('RC-tree features/audit:',n,coverage[n],flush=True)
    pd.concat(feature_frames,ignore_index=True).to_csv(OUT/'label_free_features.csv',index=False)
    write(OUT/'coverage.json',coverage)
    diag=pd.DataFrame(diagnostics);assert len(diag)==19686 and not diag.duplicated(['design','node']).any()
    diag.to_csv(OUT/'DIAGNOSTIC_ONLY_wire_validation.csv',index=False)
    gate={}
    for label,part in [('jpeg',diag[diag.design=='jpeg']),('other_12',diag[diag.design!='jpeg'])]:
        old=float(part.old_error_ns.abs().median());new=float(part.new_max_error_ns.abs().median())
        gate[label]=dict(old_median_absolute_wire_error_ns=old,corrected_median_absolute_wire_error_ns=new,
            exact_sink_median_absolute_error_ns=float(part.new_exact_sink_error_ns.abs().median()),passed=new<old*.5)
    write(OUT/'feature_gate.json',gate);print('FEATURE GATE',json.dumps(gate),flush=True)
    if not all(v['passed'] for v in gate.values()):
        write(OUT/'summary.json',dict(trained=False,reason='Feature gate failed',gate=gate));return
    prep=fit_preprocessing({n:graphs[n] for n in train},train);assert 'jpeg' not in prep['train_designs']
    arrays={n:np.column_stack([features(g,prep,paths[n]),physical[n],extra[n]]) for n,g in graphs.items()}
    targets=[]
    for n in train:
        g=graphs[n];clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        targets.append((clock-np.asarray(g['target_slack_ns'])).astype(np.float32))
    model=xgb.XGBRegressor(**BASE);model.fit(np.concatenate([arrays[n] for n in train]),np.concatenate(targets))
    assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
    model.save_model(OUT/'model.ubj');joblib.dump(prep,OUT/'preprocessing.joblib')
    predicted=predict(model.get_booster(),arrays['jpeg']);replay=xgb.Booster();replay.load_model(OUT/'model.ubj');replay.set_param({'device':'cuda:0'})
    np.testing.assert_allclose(predicted,predict(replay,arrays['jpeg']),rtol=0,atol=1e-6)
    g=graphs['jpeg'];ids=[g['node_ids'][i] for i in g['endpoint_indices']]
    old=pd.read_csv(ROOT/'results/xgboost_protected_designs_v4/predictions.csv');p=old[old.design=='jpeg'].set_index('node').loc[ids].copy()
    np.testing.assert_allclose(p.slack_ns,g['target_slack_ns'],rtol=0,atol=1e-9)
    clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')];p['candidate']=clock-predicted
    p.reset_index().to_csv(OUT/'predictions.csv',index=False)
    hits=lambda x:int((abs(x-p.slack_ns)<=.1).sum())
    accepted=hits(p.candidate)>hits(p.selected_slack_ns)
    combined=old.copy();mask=combined.design.eq('jpeg');combined.loc[mask,'selected_slack_ns']=combined.loc[mask,'node'].map(p.candidate).to_numpy()
    assert all(digest(path)==h for path,h in protected.items())
    summary=dict(trained=True,gate=gate,jpeg_previous=score(p.slack_ns,p.selected_slack_ns),jpeg_candidate=score(p.slack_ns,p.candidate),
        previous_hits=hits(p.selected_slack_ns),candidate_hits=hits(p.candidate),
        overall_previous=score(old.slack_ns,old.selected_slack_ns),overall_candidate=score(combined.slack_ns,combined.selected_slack_ns),
        accepted=accepted,protected_unchanged=True,checkpoint_replay='passed',elapsed_seconds=perf_counter()-start)
    write(OUT/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True)
    # Persist candidate only; combining a gain is a separate verification step.
    (OUT/'source.py').write_bytes(Path(__file__).read_bytes())


if __name__=='__main__':main()
