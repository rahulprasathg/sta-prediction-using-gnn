import json
from pathlib import Path
import pandas as pd
import numpy as np
R=Path('/home/rahul/fyp')
p=pd.read_csv(R/'results/xgboost_pinload_v1/gcd/predictions.csv')
d=pd.read_csv(R/'data/repaired_v1/endpoints.csv');d=d[d.design=='gcd']
p=p.merge(d[['node','node_kind','logic_depth','upstream_data_fanout_max','clock_period_ns']],on='node',validate='one_to_one')
p['error']=p.baseline-p.slack_ns;p['hit']=p.error.abs()<=.1
m=json.loads((R/'data/repaired_v1/manifest.json').read_text())['designs']['gcd']
checks=json.loads(Path(m['sources']['checks']).read_text())['checks'];mapped={}
for c in checks:
    if c['type']=='output_delay':n='port:'+c['endpoint']
    elif c['type']=='check' and c['endpoint'].endswith('/D'):n=c['endpoint'].rsplit('/',1)[0]
    else:continue
    assert n not in mapped;mapped[n]=c
for i,r in p.iterrows():
    c=mapped[r.node];assert abs(c['slack']*1e9-r.slack_ns)<1e-9
    path=c['source_path'];p.loc[i,'launch']='register' if path[0].get('instance') else 'input'
    p.loc[i,'actual_max_path_load_ff']=max(x.get('capacitance',0) for x in path)*1e15
    p.loc[i,'actual_max_path_slew_ns']=max(x.get('slew',0) for x in path)*1e9
print('GCD error summary',json.dumps(dict(n=len(p),hits=int(p.hit.sum()),underestimated_slack=int((p.error<-.1).sum()),overestimated_slack=int((p.error>.1).sum()),mean_signed_error=float(p.error.mean()),median_signed_error=float(p.error.median()),mean_true_residual=float((p.clock_period_ns-p.slack_ns).mean()),mean_predicted_residual=float((p.clock_period_ns-p.baseline).mean()))))
print(p.groupby(['node_kind','launch']).agg(n=('node','size'),hits=('hit','sum'),mean_error=('error','mean'),median_path_load_ff=('actual_max_path_load_ff','median')).to_string())
print('Worst errors:');print(p.loc[p.error.abs().sort_values(ascending=False).index].head(8).to_string(index=False))
phys=pd.read_csv(R/'results/xgboost_physical_full_v1/gcd/predictions.csv')
q=p.merge(phys[['node','physical']],on='node',validate='one_to_one')
h=(q.physical-q.slack_ns).abs()<=.1
print('Existing physical candidate:',json.dumps(dict(hits=int(h.sum()),accuracy=float(h.mean()*100),mae=float((q.physical-q.slack_ns).abs().mean()),gained=int((h&~q.hit).sum()),lost=int((~h&q.hit).sum()))))
import joblib
import xgboost as xgb
from xgboost_oof_correction import load_graphs,path_baseline,features
from xgboost_physical_features import prepare
g=load_graphs()['gcd'];folder=R/'results/xgboost_physical_full_v1/gcd'
prep=joblib.load(folder/'preprocessing.joblib')
assert len(prep['train_designs'])==12 and 'gcd' not in prep['train_designs']
extra,_=prepare({'gcd':g})
X=np.column_stack([features(g,prep,path_baseline(g)),extra['gcd']])
model=xgb.Booster();model.load_model(folder/'model.ubj');model.set_param({'device':'cuda:0','nthread':4})
clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
slack=clock-model.predict(xgb.DMatrix(X,nthread=4))
ids=[g['node_ids'][i] for i in g['endpoint_indices']]
np.testing.assert_allclose(slack,phys.set_index('node').loc[ids,'physical'],atol=1e-6,rtol=1e-6)
print('PASS: physical GCD checkpoint replayed; preprocessing trained on 12 designs excluding GCD')
