"""Reproduce one fixed whole-design holdout using cached label-free features."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from xgboost_pinload_experiment import ROOT, load_graphs, fit_preprocessing, path_baseline, digest, EXPECTED_SHA
from xgboost_oof_correction import BASE, features, predict
from pin_timing_features import NAMES

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-design',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--device',default='cuda:0',choices=['cuda:0','cpu'])
    args=parser.parse_args()
    assert digest(ROOT/'data/repaired_v1/endpoints.csv')==EXPECTED_SHA
    graphs=load_graphs(); assert args.test_design in graphs
    assert not args.output.exists(), 'Choose a new output directory; accepted results are immutable'
    train=sorted(set(graphs)-{args.test_design}); prep=fit_preprocessing({n:graphs[n] for n in train},train)
    source=ROOT/'results/xgboost_pin_timing_v1/label_free_features.csv'; cache=pd.read_csv(source)
    matrices={}; physical={}; clocks={}; ids={}
    for name,g in graphs.items():
        ids[name]=[g['node_ids'][i] for i in g['endpoint_indices']]
        timing=cache[cache.design==name].set_index('node').loc[ids[name],NAMES].to_numpy(dtype=np.float32)
        matrices[name]=np.column_stack([features(g,prep,path_baseline(g)),timing])
        physical[name]=timing[:,NAMES.index('pin_physical_residual_ns')]
        clocks[name]=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
    target=np.concatenate([(clocks[n]-graphs[n]['target_slack_ns']-physical[n]).astype(np.float32) for n in train])
    params={**BASE,'device':args.device}; model=xgb.XGBRegressor(**params)
    model.fit(np.concatenate([matrices[n] for n in train]),target)
    args.output.mkdir(parents=True); model.save_model(args.output/'model.ubj'); joblib.dump(prep,args.output/'preprocessing.joblib')
    n=args.test_design; predicted=clocks[n]-physical[n]-predict(model.get_booster(),matrices[n])
    actual=np.asarray(graphs[n]['target_slack_ns']); hits=int((abs(predicted-actual)<=.1).sum())
    pd.DataFrame(dict(design=n,node=ids[n],slack_ns=actual,predicted_slack_ns=predicted)).to_csv(args.output/'predictions.csv',index=False)
    record=dict(test_design=n,train_designs=train,params=params,correct=hits,endpoints=len(actual),within_100ps_pct=100*hits/len(actual),dataset_sha256=EXPECTED_SHA,feature_sha256=digest(source),target='clock_period_ns - slack_ns - pin_physical_residual_ns')
    (args.output/'metrics.json').write_text(json.dumps(record,indent=2)); print(json.dumps(record,indent=2))
if __name__=='__main__':main()
