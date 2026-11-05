"""Read-only model evaluation: training versus whole-design holdout fit."""
import json
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from xgboost_oof_correction import ROOT, CONTROL, features, predict, load_graphs, path_baseline, score

def main():
    graphs=load_graphs();paths={n:path_baseline(g) for n,g in graphs.items()};rows=[]
    out=ROOT/'results/xgboost_fit_gap_v1';out.mkdir(exist_ok=False)
    for held in sorted(graphs):
        prep=joblib.load(CONTROL/held/'preprocessing.joblib')
        assert set(prep['train_designs'])==set(graphs)-{held}
        model=xgb.Booster();model.load_model(CONTROL/held/'baseline.ubj');model.set_param({'device':'cuda:0','nthread':4})
        errors={'train':[],'holdout':[]}
        for name,g in graphs.items():
            p=predict(model,features(g,prep,paths[name]))
            clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
            actual=np.asarray(g['target_slack_ns']);slack=clock-p
            if name==held:
                saved=pd.read_csv(CONTROL/held/'predictions.csv').set_index('node')
                ids=[g['node_ids'][i] for i in g['endpoint_indices']]
                np.testing.assert_allclose(slack,saved.loc[ids,'baseline'],rtol=1e-6,atol=1e-6)
            errors['holdout' if name==held else 'train'].extend(slack-actual)
        row={'heldout_design':held}
        for kind,e in errors.items():
            row[kind]=score(np.zeros(len(e)),np.asarray(e))
        rows.append(row);print(json.dumps(row),flush=True)
    result={'folds':rows,'mean_training_accuracy_pct':float(np.mean([r['train']['within_100ps_pct'] for r in rows])),
        'mean_training_mae_ns':float(np.mean([r['train']['mae_ns'] for r in rows])),
        'note':'Training rows repeat across fitted models; these are model-averaged training metrics, not unseen accuracy. Original models unchanged; no training performed.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='folds'}),flush=True)

if __name__=='__main__':main()
