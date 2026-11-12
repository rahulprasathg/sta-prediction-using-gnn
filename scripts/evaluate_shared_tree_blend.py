"""Follow-up ablation: keep the 90/10 blend and use one shared endpoint tree."""
import json
from pathlib import Path
import pandas as pd
from train_gnn_standardized import score

root = Path(__file__).resolve().parents[1] / 'results/endpoint_specialists_v1'
folds = []
tables = []
for path in sorted(root.glob('*/predictions.csv')):
    frame = pd.read_csv(path)
    for seed in (42, 43, 44):
        col = f'shared_blend_{seed}'
        frame[col] = .9*frame.endpoint_only + .1*frame[f'prior_{seed}']
        folds.append(dict(design=path.parent.name, model=col, **score(frame.slack_ns,frame[col])))
    tables.append(frame)
pooled = pd.concat(tables)
assert len(tables)==13 and len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
folds = pd.DataFrame(folds)
folds.to_csv(root/'shared_blend_folds.csv',index=False)
scores = [dict(model=n, macro_mae_ns=folds.loc[folds.model==n,'mae_ns'].mean(), **score(pooled.slack_ns,pooled[n]))
          for n in pooled if n.startswith('shared_blend_')]
(root/'shared_blend_results.json').write_text(json.dumps(scores,indent=2))
print(json.dumps(scores))
