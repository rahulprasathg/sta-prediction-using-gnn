"""One jpeg holdout candidate: physical control plus launch-separated features."""
import json
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from xgboost_pinload_experiment import ROOT, digest, load_graphs, fit_preprocessing, path_baseline, score, EXPECTED_SHA
from xgboost_physical_features import prepare
from xgboost_oof_correction import features, predict, BASE
from jpeg_launch_candidate import NAMES, launch_tests

OUT = ROOT / 'results/xgboost_jpeg_physical_launch_v1'


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False))


def main():
    start=perf_counter(); assert torch.cuda.is_available(); torch.set_num_threads(4)
    graphs=load_graphs(); train=sorted(set(graphs)-{'jpeg'}); launch_tests()
    prior=ROOT/'results/xgboost_jpeg_launch_v1'
    protocol=json.loads((prior/'protocol.json').read_text())
    for filename, expected in protocol['source_hashes'].items():
        local=Path(__file__).with_name(filename)
        if not local.is_file(): local=ROOT/'scripts'/filename
        assert digest(local)==expected, filename
    for n, hashes in json.loads((prior/'input_hashes.json').read_text()).items():
        assert digest(ROOT/'designs'/n/'constraint.sdc')==hashes['sdc']
        assert digest(ROOT/'data/repaired_v1'/n/'constraint_features.csv')==hashes['constraints']
    frozen={str(p):digest(p) for name in ('xgboost_physical_full_v1','xgboost_pinload_v1','xgboost_protected_designs_v1')
            for p in (ROOT/'results'/name).rglob('*') if p.is_file()}
    cached=pd.read_csv(prior/'features.csv'); assert len(cached)==19686 and not cached.duplicated(['design','node']).any()
    cached=cached.set_index(['design','node']); extra={}
    for n,g in graphs.items():
        ids=[g['node_ids'][i] for i in g['endpoint_indices']]
        assert set(cached.loc[n].index)==set(ids)
        extra[n]=cached.loc[[(n,i) for i in ids],NAMES].to_numpy(np.float32)
        assert np.isfinite(extra[n]).all()
    physical, provenance=prepare(graphs)
    assert provenance==json.loads((ROOT/'results/xgboost_physical_full_v1/protocol.json').read_text())['physical']
    paths={n:path_baseline(g) for n,g in graphs.items()}
    prep=fit_preprocessing({n:graphs[n] for n in train},train)
    assert set(prep['train_designs'])==set(train) and len(train)==12
    arrays={n:np.column_stack([features(g,prep,paths[n]),physical[n],extra[n]]) for n,g in graphs.items()}
    control=ROOT/'results/xgboost_physical_full_v1/jpeg'
    original_prep=joblib.load(control/'preprocessing.joblib')
    original_x=np.column_stack([features(graphs['jpeg'],original_prep,paths['jpeg']),physical['jpeg']])
    np.testing.assert_array_equal(arrays['jpeg'][:,:-len(NAMES)],original_x)
    old=xgb.Booster();old.load_model(control/'model.ubj');old.set_param({'device':'cuda:0','nthread':4})
    g=graphs['jpeg']; ids=[g['node_ids'][i] for i in g['endpoint_indices']]
    clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
    saved=pd.read_csv(control/'predictions.csv').set_index('node');assert saved.index.is_unique and set(saved.index)==set(ids)
    saved=saved.loc[ids]
    np.testing.assert_allclose(clock-predict(old,original_x),saved.physical,rtol=0,atol=1e-6)
    np.testing.assert_allclose(saved.slack_ns,g['target_slack_ns'],rtol=0,atol=1e-9)
    OUT.mkdir(exist_ok=False)
    write(OUT/'protocol.json',dict(test_design='jpeg',train_designs=train,params=BASE,dataset_sha256=EXPECTED_SHA,
        added_features=NAMES,cached_feature_file=str(prior/'features.csv'),cached_feature_sha256=digest(prior/'features.csv'),
        cached_protocol_sha256=digest(prior/'protocol.json'),physical_sources=provenance,frozen_artifact_hashes=frozen,
        source_sha256=digest(__file__),gpu=torch.cuda.get_device_name(0),
        scope='Exploratory inspected jpeg holdout. Existing physical features plus fixed launch-separated features. No held-out fitting, offset calibration, early stopping or hyperparameter search. All controls preserved.',
        limitation=protocol['limitations']))
    targets=[]
    for n in train:
        b=graphs[n]; c=np.asarray(b['endpoint_constraints'])[:,b['constraint_names'].index('clock_period_ns')]
        targets.append((c-np.asarray(b['target_slack_ns'])).astype(np.float32))
    model=xgb.XGBRegressor(**BASE);model.fit(np.concatenate([arrays[n] for n in train]),np.concatenate(targets))
    assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
    model.save_model(OUT/'model.ubj');joblib.dump(prep,OUT/'preprocessing.joblib')
    residual=predict(model.get_booster(),arrays['jpeg'])
    replay=xgb.Booster();replay.load_model(OUT/'model.ubj');replay.set_param({'device':'cuda:0','nthread':4})
    np.testing.assert_allclose(residual,predict(replay,arrays['jpeg']),rtol=0,atol=1e-6)
    saved['candidate']=clock-residual;saved.reset_index().to_csv(OUT/'predictions.csv',index=False)
    assert all(digest(p)==h for p,h in frozen.items()),'Protected file changed'
    old_ok=abs(saved.baseline-saved.slack_ns)<=.1;new_ok=abs(saved.candidate-saved.slack_ns)<=.1
    summary={m:score(saved.slack_ns,saved[m]) for m in ('baseline','physical','candidate')}
    summary.update(gained=int((~old_ok & new_ok).sum()),lost=int((old_ok & ~new_ok).sum()),
        hits=int(new_ok.sum()),protected_artifacts_unchanged=True,checkpoint_replay='passed',
        elapsed_seconds=perf_counter()-start,promoted=False)
    write(OUT/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True)
    print("Saved JPEG candidate; full predictions in predictions.csv",flush=True)


if __name__=='__main__':main()
