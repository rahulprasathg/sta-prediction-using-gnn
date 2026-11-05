import sys
from pathlib import Path
import pandas as pd
import numpy as np
root=Path('/home/rahul/fyp')
data=pd.read_csv(root/'data/repaired_v1/endpoints.csv')
print('Constraints by design:')
print(data.groupby('design')[['clock_period_ns','configured_input_delay_ns','endpoint_output_delay_ns']].max().to_string())
print('Validation bias and accuracy by design:')
for p in sorted((root/'results/xgboost_robust_pilot_v2').glob('fold_*_predictions.csv')):
    for name,g in pd.read_csv(p).groupby('design'):
        print(name, {m:{'bias':round(float((g[m]-g.slack_ns).mean()),4),'within100':round(float((abs(g[m]-g.slack_ns)<=.1).mean()*100),2)} for m in ['baseline','robust']})
