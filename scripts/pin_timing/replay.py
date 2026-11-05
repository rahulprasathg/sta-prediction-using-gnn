"""Replay all 13 uniform physics models and verify the exact retained v8 configuration."""
import argparse
import json
import numpy as np
import pandas as pd
import joblib
import xgboost as xgb
from xgboost_pinload_experiment import ROOT,load_graphs,path_baseline,digest,EXPECTED_SHA
from xgboost_oof_correction import features,predict
from pin_timing_features import NAMES

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--device',choices=['cpu','cuda:0'],default='cpu');args=parser.parse_args()
    assert digest(ROOT/'data/repaired_v1/endpoints.csv')==EXPECTED_SHA
    bundle=json.loads((ROOT/'results/xgboost_protected_designs_v8/replay_bundle.json').read_text())
    for name,expected in bundle['sha256'].items():assert digest(ROOT/name)==expected, name
    graphs=load_graphs();timing_file=ROOT/'results/xgboost_pin_timing_v1/label_free_features.csv';cached=pd.read_csv(timing_file)
    saved=pd.read_csv(ROOT/'results/xgboost_protected_designs_v8/predictions.csv').set_index(['design','node'])
    labels=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv').set_index(['design','node'])
    uniform=pd.read_csv(ROOT/'results/xgboost_pin_timing_other_designs_v1/uniform_recipe_predictions.csv').set_index(['design','node'])
    assert saved.index.is_unique and set(saved.index)==set(labels.index) and len(saved)==19686
    total=0;uniform_total=0
    for name,g in sorted(graphs.items()):
        ids=[g['node_ids'][i] for i in g['endpoint_indices']];rec=bundle['designs'][name]
        prep=joblib.load(ROOT/rec['uniform_preprocessing']);assert set(prep['train_designs'])==set(graphs)-{name}
        timing=cached[cached.design==name].set_index('node').loc[ids,NAMES].to_numpy(dtype=np.float32)
        x=np.column_stack([features(g,prep,path_baseline(g)),timing])
        clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        b=xgb.Booster();b.load_model(ROOT/rec['uniform_model']);b.set_param({'device':args.device,'nthread':4})
        pred=clock-timing[:,6]-predict(b,x)
        np.testing.assert_allclose(pred,uniform.loc[name].loc[ids].selected_slack_ns,rtol=0,atol=1e-6)
        actual=labels.loc[name].loc[ids].slack_ns.to_numpy();uniform_total+=int((abs(pred-actual)<=.1).sum())
        if 'fallback_inputs' in rec:
            f=np.load(ROOT/rec['fallback_inputs'],allow_pickle=False);assert list(f['node'])==ids
            fp=joblib.load(ROOT/rec['retained_preprocessing']);assert set(fp['train_designs'])==set(graphs)-{name}
            b.load_model(ROOT/rec['retained_model']);b.set_param({'device':args.device,'nthread':4});pred=clock-predict(b,f['x'])
        np.testing.assert_allclose(pred,saved.loc[name].loc[ids].selected_slack_ns,rtol=0,atol=1e-6)
        np.testing.assert_allclose(saved.loc[name].loc[ids].slack_ns,actual,rtol=0,atol=1e-12)
        hits=int((abs(pred-actual)<=.1).sum());total+=hits;print(f'{name}: {hits}/{len(ids)} ({100*hits/len(ids):.4f}%)')
    assert total==uniform_total==18469
    print('PASS: exact retained v8 and uniform recipe: 18469/19686 = 93.8179416844458% within +/-0.1 ns')
    print('PASS: checkpoint replay, training exclusions, dataset alignment and bundle hashes')
if __name__=='__main__':main()
