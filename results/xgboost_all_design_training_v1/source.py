"""TRAINING-SET comparison only: original features vs GCD physical recipe."""
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost_pinload_experiment import ROOT, digest, load_graphs, path_baseline, score, EXPECTED_SHA
from xgboost_physical_features import prepare
from xgboost_oof_correction import features, predict, BASE

OUT=ROOT/'results/xgboost_all_design_training_v1'


def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False))


def main():
    start=perf_counter();assert torch.cuda.is_available();torch.set_num_threads(4)
    assert not OUT.exists()
    graphs=load_graphs();names=sorted(graphs);assert len(names)==13
    # Keep the holdout loader's <=12 guard intact; explicitly separate training mode.
    gs=[graphs[n] for n in names]
    prep=dict(train_designs=names,dataset_sha256=EXPECTED_SHA,evaluation_mode='training_set',
        schema={k:gs[0][k] for k in ('categorical_names','numeric_names','constraint_names')},
        categories=OneHotEncoder(handle_unknown='ignore',sparse_output=False).fit(np.concatenate([np.asarray(g['node_categories'],dtype=object) for g in gs])),
        numeric=StandardScaler().fit(np.concatenate([np.asarray(g['node_numeric'],dtype=float) for g in gs])),
        constraints=StandardScaler().fit(np.concatenate([np.asarray(g['endpoint_constraints'],dtype=float) for g in gs])))
    frozen={str(p):digest(p) for dirname in ('xgboost_pinload_v1','xgboost_physical_full_v1',
        'xgboost_protected_designs_v1','xgboost_protected_designs_v2','xgboost_protected_designs_v3',
        'xgboost_s_design_launch_v1','xgboost_s510_launch_v1','xgboost_s_output_specialists_v1')
        for p in (ROOT/'results'/dirname).rglob('*') if p.is_file()}
    physical,provenance=prepare(graphs)
    assert provenance==json.loads((ROOT/'results/xgboost_physical_full_v1/protocol.json').read_text())['physical']
    arrays={n:features(g,prep,path_baseline(g)) for n,g in graphs.items()}
    frames=[];targets=[]
    for n in names:
        g=graphs[n];clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        slack=np.asarray(g['target_slack_ns'])
        targets.append((clock-slack).astype(np.float32))
        frames.append(pd.DataFrame(dict(design=n,node=[g['node_ids'][i] for i in g['endpoint_indices']],clock_period_ns=clock,slack_ns=slack)))
    data=pd.concat(frames,ignore_index=True);assert len(data)==19686 and not data.duplicated(['design','node']).any()
    truth=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv').set_index(['design','node']).sort_index()
    np.testing.assert_allclose(data.set_index(['design','node']).sort_index().slack_ns,truth.slack_ns,rtol=0,atol=1e-9)
    OUT.mkdir();joblib.dump(prep,OUT/'preprocessing.joblib')
    write(OUT/'protocol.json',dict(evaluation_mode='training_set',train_designs=names,evaluation_designs=names,
        training_endpoints=len(data),params=BASE,dataset_sha256=EXPECTED_SHA,physical_sources=provenance,
        source_sha256=digest(__file__),frozen_hashes=frozen,device=torch.cuda.get_device_name(0),
        rule='Two fixed fits on all 13 designs, same labels/features/parameters except physical augmentation. If AES improves and no other design loses training hits, use physical globally; if AES improves but others lose, physical for AES only and original for all others; otherwise retain original everywhere.',
        scope='In-sample training-set accuracy, not held-out or unseen-circuit accuracy. Separate from 64.69% uniform holdout baseline and 66.01% retrospective selection. No labels or identifiers as input features.'))
    y=np.concatenate(targets)
    for kind in ('original','physical'):
        x=np.concatenate([arrays[n] if kind=='original' else np.column_stack([arrays[n],physical[n]]) for n in names])
        assert np.isfinite(x).all()
        model=xgb.XGBRegressor(**BASE);model.fit(x,y)
        assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
        model.save_model(OUT/(kind+'.ubj'));residual=predict(model.get_booster(),x)
        replay=xgb.Booster();replay.load_model(OUT/(kind+'.ubj'));replay.set_param({'device':'cuda:0','nthread':4})
        np.testing.assert_allclose(residual,predict(replay,x),rtol=0,atol=1e-6)
        data[kind]=data.clock_period_ns-residual
        print(kind,json.dumps(score(data.slack_ns,data[kind])),flush=True)
    rows=[]
    for n,p in data.groupby('design'):
        old=int((abs(p.original-p.slack_ns)<=.1).sum());new=int((abs(p.physical-p.slack_ns)<=.1).sum())
        rows.append(dict(design=n,endpoints=len(p),original_hits=old,physical_hits=new,
                         original_training_accuracy=old/len(p)*100,physical_training_accuracy=new/len(p)*100,gain_hits=new-old))
    table=pd.DataFrame(rows);aes_gain=int(table.set_index('design').loc['aes','gain_hits'])
    losers=table.loc[(table.design!='aes') & (table.gain_hits<0),'design'].tolist()
    mode='physical_all' if aes_gain>0 and not losers else 'physical_aes_only' if aes_gain>0 else 'original_all'
    use_physical=np.ones(len(data),dtype=bool) if mode=='physical_all' else data.design.eq('aes').to_numpy() if mode=='physical_aes_only' else np.zeros(len(data),dtype=bool)
    data['selected']=np.where(use_physical,data.physical,data.original)
    if mode=='physical_aes_only':np.testing.assert_array_equal(data.loc[data.design!='aes','selected'],data.loc[data.design!='aes','original'])
    assert all(digest(p)==h for p,h in frozen.items())
    table['selected_training_accuracy']=[score(p.slack_ns,p.selected)['within_100ps_pct'] for _,p in data.groupby('design')]
    summary={k:score(data.slack_ns,data[k]) for k in ('original','physical','selected')}
    summary.update(evaluation_mode='training_set',selection_mode=mode,aes_gain_hits=aes_gain,
        other_designs_that_lost_with_physical=losers,protected_artifacts_unchanged=True,
        checkpoint_replay='both passed',elapsed_seconds=perf_counter()-start)
    write(OUT/'summary.json',summary);table.to_csv(OUT/'per_design_metrics.csv',index=False);data.to_csv(OUT/'predictions.csv',index=False)
    write(OUT/'model_manifest.json',dict(evaluation_mode='training_set',selection_mode=mode,
        original_model=str(OUT/'original.ubj'),physical_model=str(OUT/'physical.ubj'),preprocessing=str(OUT/'preprocessing.joblib'),
        sha256={f:digest(OUT/f) for f in ('original.ubj','physical.ubj','preprocessing.joblib','predictions.csv')}))
    (OUT/'source.py').write_bytes(Path(__file__).read_bytes())
    (OUT/'README.md').write_text('# Training-set comparison\n\nBoth models train and are evaluated on all 13 designs and 19,686 endpoints. These are in-sample scores, not holdout results. Prior checkpoints remain intact.\n\nSelection: '+mode+'\n')
    print(table.to_string(index=False),flush=True);print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()
