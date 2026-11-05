"""Select baseline tree count using pair-excluded inner holdouts; no retraining."""
import json
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from xgboost_oof_correction import ROOT, CONTROL, features, load_graphs, path_baseline, score, digest

COUNTS=[50,100,150,200,250,300]
OUT=ROOT/'results/xgboost_treecount_v1'
PAIRS=ROOT/'results/xgboost_oof_correction_v1/pairs'

def main():
    OUT.mkdir(exist_ok=False)
    protocol=dict(counts=COUNTS,rule='Maximize pooled inner within100ps; require >=1pp gain over300 and inner MAE<=1.05 times300. Otherwise retain300. Tie chooses fewer trees.',
        validation='For outer A, each inner B model excludes BOTH A and B. Selection uses only the other12 designs. No outer labels in selection.',
        scope='Exploratory previously inspected circuits; no retraining, no new features or data.',source_sha256=digest(__file__))
    (OUT/'protocol.json').write_text(json.dumps(protocol,indent=2))
    graphs=load_graphs();names=sorted(graphs);paths={n:path_baseline(g) for n,g in graphs.items()}
    inner={outer:{k:[] for k in COUNTS} for outer in names}
    for num,folder in enumerate(sorted(PAIRS.iterdir()),1):
        meta=json.loads((folder/'metadata.json').read_text());a,b=meta['excluded']
        assert set(meta['train_designs'])==set(names)-{a,b}
        prep=joblib.load(folder/'preprocessing.joblib');assert prep['train_designs']==meta['train_designs']
        model=xgb.Booster();model.load_model(folder/'model.ubj');model.set_param({'device':'cuda:0','nthread':4})
        assert model.num_boosted_rounds()==300
        for outer,validation in [(a,b),(b,a)]:
            g=graphs[validation];dm=xgb.DMatrix(features(g,prep,paths[validation]),nthread=4)
            clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
            target=clock-np.asarray(g['target_slack_ns'])
            for k in COUNTS:
                p=model.predict(dm,iteration_range=(0,k));inner[outer][k].extend(p-target)
                if k==300:
                    saved=pd.read_csv(folder/f'{validation}.csv')
                    assert saved.node.tolist()==[g['node_ids'][i] for i in g['endpoint_indices']]
                    np.testing.assert_allclose(p,saved.predicted_residual_ns,atol=1e-6,rtol=1e-6)
        if num%13==0: print(f'Validated inner checkpoints: {num}/78',flush=True)
    selections={};inner_rows=[]
    for outer in names:
        counts=inner[outer]
        m={k:score(np.zeros(len(e)),np.asarray(e)) for k,e in counts.items()}
        assert all(v['endpoints']==19686-len(graphs[outer]['endpoint_indices']) for v in m.values())
        eligible=[k for k in COUNTS if m[k]['within_100ps_pct']>=m[300]['within_100ps_pct']+1 and m[k]['mae_ns']<=1.05*m[300]['mae_ns']]
        selected=max(eligible,key=lambda k:(m[k]['within_100ps_pct'],-k)) if eligible else 300
        selections[outer]=selected
        inner_rows.extend(dict(outer=outer,trees=k,**v) for k,v in m.items())
    # Freeze every selection before any outer-label evaluation.
    (OUT/'selected_counts.json').write_text(json.dumps(selections,indent=2))
    pd.DataFrame(inner_rows).to_csv(OUT/'inner_metrics.csv',index=False)
    tables=[];folds=[]
    for outer in names:
        g=graphs[outer];prep=joblib.load(CONTROL/outer/'preprocessing.joblib')
        model=xgb.Booster();model.load_model(CONTROL/outer/'baseline.ubj');model.set_param({'device':'cuda:0','nthread':4})
        dm=xgb.DMatrix(features(g,prep,paths[outer]),nthread=4)
        clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        baseline=clock-model.predict(dm);candidate=clock-model.predict(dm,iteration_range=(0,selections[outer]))
        f=pd.DataFrame(dict(design=outer,node=[g['node_ids'][i] for i in g['endpoint_indices']],slack_ns=g['target_slack_ns'],baseline=baseline,selected=candidate))
        saved=pd.read_csv(CONTROL/outer/'predictions.csv').set_index('node')
        np.testing.assert_allclose(baseline,saved.loc[f.node,'baseline'],rtol=1e-6,atol=1e-6)
        f.to_csv(OUT/f'{outer}.csv',index=False);tables.append(f)
        row={m:score(f.slack_ns,f[m]) for m in ['baseline','selected']}
        folds.extend(dict(design=outer,trees=selections[outer],model=m,**v) for m,v in row.items())
        print(outer,selections[outer],json.dumps(row),flush=True)
    pooled=pd.concat(tables,ignore_index=True);assert len(pooled)==19686 and not pooled.duplicated(['design','node']).any()
    summary={m:score(pooled.slack_ns,pooled[m]) for m in ['baseline','selected']}
    summary['gain_pp']=summary['selected']['within_100ps_pct']-summary['baseline']['within_100ps_pct']
    summary['selected_counts']=selections
    summary['ninety_percent_achieved']=summary['selected']['within_100ps_pct']>=90
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2));pd.DataFrame(folds).to_csv(OUT/'fold_metrics.csv',index=False)
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':main()
