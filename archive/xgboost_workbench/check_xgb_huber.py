import json
from pathlib import Path
import numpy as np
import xgboost as xgb
root=Path('/home/rahul/fyp/results/xgboost_robust_pilot_v1')
for path in sorted(root.glob('*robust.ubj')):
    b=xgb.Booster();b.load_model(path)
    print(path.name,json.loads(b.save_config())['learner']['learner_model_param'])
x=np.linspace(0,1,1000,dtype=np.float32)[:,None]
y=.2+1.5*x[:,0]
for label,opts in [('auto',{}),('train_median',{'base_score':float(np.median(y))}),('bounded',{'base_score':float(np.median(y)),'max_delta_step':.1})]:
    m=xgb.XGBRegressor(n_estimators=300,max_depth=4,learning_rate=.05,tree_method='hist',device='cuda:0',objective='reg:pseudohubererror',huber_slope=.1,n_jobs=4,**opts)
    m.fit(x,y);p=m.get_booster().predict(xgb.DMatrix(x))
    print(label, 'initial',json.loads(m.get_booster().save_config())['learner']['learner_model_param']['base_score'],'MAE',float(abs(p-y).mean()),'range',float(p.min()),float(p.max()))
