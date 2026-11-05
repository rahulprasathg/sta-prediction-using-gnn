"""Single fixed refit after correcting sink-specific wire propagation; no search."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import joblib
import torch
import xgboost as xgb
from sink_launch_features import extract, NAMES, propagate_launch, launch_tests
from spef_elmore import read_elmore
from jpeg_liberty_candidate import read_tables
from xgboost_pinload_experiment import ROOT, LIB, digest, read_liberty, load_graphs, fit_preprocessing, path_baseline
from xgboost_physical_features import read_spef
from xgboost_oof_correction import BASE, features, predict

OUT=ROOT/'results/xgboost_jpeg_sink_fix_v1'
def main():
    assert torch.cuda.is_available(); torch.set_num_threads(4); launch_tests()
    g=dict(node_ids=['driver','near','far','capture','after'],register_indices=[3],edges=[[0,1],[0,2],[1,3],[3,4]])
    costs=np.array([[.01],[0.],[0.],[.02],[0.]])
    a=propagate_launch(g,costs,{0:{0}},{3:0},1,{(0,1):.001,(0,2):.2,(1,3):.003,(3,4):.004},{0:.005})
    np.testing.assert_allclose(a[1,0,0,0],.016); np.testing.assert_allclose(a[2,0,0,0],.215)
    np.testing.assert_allclose(a[3,0,0,0],.019); np.testing.assert_allclose(a[4,0,1,0],.024); assert np.isneginf(a[4,0,0,0])
    print('PASS: separate near/far branches, PI wire, register boundaries',flush=True)
    OUT.mkdir(exist_ok=False)
    oldroot=ROOT/'results/xgboost_protected_designs_v5'; protected={str(p):digest(p) for p in oldroot.rglob('*') if p.is_file()}
    graphs=load_graphs(); train=sorted(set(graphs)-{'jpeg'}); lib=read_liberty(LIB); tables=read_tables()
    manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text()); prev=ROOT/'results/xgboost_jpeg_elmore_v1'
    provenance=json.loads((prev/'protocol.json').read_text())['sources']; cached=pd.read_csv(prev/'label_free_features.csv')
    columns=[c for c in cached.columns if c not in ['design','node']]; assert len(columns)==19
    protocol=dict(train_designs=train,test_design='jpeg',params=BASE,blend_corrected_weight=.75,slack_offset_ns=.05769403076171897,scope='Exploratory; fixed correction and existing blend, no test-label fitting or search.',protected=protected,sources=provenance,source_hashes={str(p):digest(p) for p in [Path(__file__),Path(__file__).with_name('sink_launch_features.py')]})
    (OUT/'protocol.json').write_text(json.dumps(protocol,indent=2))
    extra={}; paths={}; frames=[]
    for n,full in graphs.items():
        rec=manifest['designs'][n]; net=Path(rec['sources']['netlist']); sp=Path(provenance['sources'][n]['spef'])
        assert digest(net)==rec['sha256']['netlist']; assert digest(sp)==provenance['sources'][n]['spef_sha256']
        _,sinks,_=read_elmore(sp,lib)
        g={k:full[k] for k in ['node_ids','edges','register_indices','endpoint_indices']}
        ids=[g['node_ids'][i] for i in g['endpoint_indices']]
        constraints=pd.read_csv(ROOT/'data/repaired_v1'/n/'constraint_features.csv').set_index('node')
        launch=extract(n,g,net.read_text(),(ROOT/'designs'/n/'constraint.sdc').read_text(),constraints,lib,tables,read_spef(sp),sinks)
        old=cached[cached.design==n].set_index('node').loc[ids,columns].to_numpy(dtype=np.float32)
        extra[n]=np.column_stack([old[:,:8],launch]); paths[n]=path_baseline(full)
        f=pd.DataFrame(extra[n],columns=columns); f.insert(0,'node',ids); f.insert(0,'design',n); frames.append(f)
        print('Corrected features:',n,'max launch-delay change ns',float(np.max(np.abs(old[:,8:]-launch))),flush=True)
    pd.concat(frames,ignore_index=True).to_csv(OUT/'label_free_features.csv',index=False)
    prep=fit_preprocessing({n:graphs[n] for n in train},train); assert 'jpeg' not in prep['train_designs']
    arrays={n:np.column_stack([features(g,prep,paths[n]),extra[n]]) for n,g in graphs.items()}
    clocks={n:np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')] for n,g in graphs.items()}
    model=xgb.XGBRegressor(**BASE); model.fit(np.concatenate([arrays[n] for n in train]),np.concatenate([(clocks[n]-graphs[n]['target_slack_ns']).astype(np.float32) for n in train]))
    model.save_model(OUT/'model.ubj'); joblib.dump(prep,OUT/'preprocessing.joblib')
    pred=predict(model.get_booster(),arrays['jpeg']); replay=xgb.Booster(); replay.load_model(OUT/'model.ubj'); replay.set_param({'device':'cuda:0'})
    np.testing.assert_allclose(pred,predict(replay,arrays['jpeg']),rtol=0,atol=1e-6)
    old=pd.read_csv(oldroot/'predictions.csv'); ids=[graphs['jpeg']['node_ids'][i] for i in graphs['jpeg']['endpoint_indices']]
    p=old[old.design=='jpeg'].set_index('node').loc[ids].copy(); np.testing.assert_allclose(p.slack_ns,graphs['jpeg']['target_slack_ns'],rtol=0,atol=1e-9)
    baseline=pd.read_csv(ROOT/'results/xgboost_jpeg_validated_blend_v1/predictions.csv').set_index('node').loc[ids,'selected_slack_ns']
    p['corrected_slack_ns']=clocks['jpeg']-pred; p['candidate_slack_ns']=.25*baseline+.75*p.corrected_slack_ns+protocol['slack_offset_ns']
    p.reset_index().to_csv(OUT/'predictions.csv',index=False)
    before=int((abs(p.selected_slack_ns-p.slack_ns)<=.1).sum()); after=int((abs(p.candidate_slack_ns-p.slack_ns)<=.1).sum())
    assert all(digest(path)==h for path,h in protected.items())
    summary=dict(jpeg_before_hits=before,jpeg_after_hits=after,jpeg_after_pct=100*after/len(p),overall_candidate_pct=100*(13721+after-before)/19686,accepted=after>before,protected_unchanged=True,checkpoint_replay='passed')
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)); (OUT/'source.py').write_bytes(Path(__file__).read_bytes()); (OUT/'sink_launch_features.py').write_bytes(Path(__file__).with_name('sink_launch_features.py').read_bytes())
    print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
