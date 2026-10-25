"""Summarize held-out repaired-design results and benchmark saved local-GPU models."""
from pathlib import Path
from time import perf_counter
import json, math, hashlib
import joblib, numpy as np, pandas as pd, xgboost as xgb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1];O=R/'results/xgboost_repaired_v1';D=R/'data/repaired_v1/endpoints.csv'
def main():
    data=pd.read_csv(D);digest=hashlib.sha256(D.read_bytes()).hexdigest()
    rows=[];bench=[];designs=list(data.design.unique())
    fig,axes=plt.subplots(4,4,figsize=(16,15))
    for ax,design in zip(axes.flat,designs):
        folder=O/design;report=json.loads((folder/'metrics.json').read_text())
        assert report['dataset_sha256']==digest and report['test_design']==design
        assert set(report['train_designs'])==set(designs)-{design} and report['training_device'].startswith('cuda')
        predictions=pd.read_csv(folder/'predictions.csv');test=data[data.design==design].copy()
        assert not predictions.node.duplicated().any() and set(predictions.node)==set(test.node)
        predictions=predictions.set_index('node').loc[test.node]
        actual=test.slack_ns.to_numpy();pred=predictions.predicted_slack_ns.to_numpy()
        np.testing.assert_allclose(predictions.slack_ns,actual,rtol=0,atol=1e-12)
        assert np.isfinite(pred).all()
        violations=actual<0;alarms=pred<0;tp=int((violations&alarms).sum());fn=int((violations&~alarms).sum());fp=int((~violations&alarms).sum())
        row={'design':design,'role':'development' if design in {'gcd','jpeg'} else 'exploratory_evaluation','endpoints':len(test),'mae_ns':float(np.abs(actual-pred).mean()),'rmse_ns':float(np.sqrt(np.mean((actual-pred)**2))),'mean_baseline_mae_ns':report['training_mean_baseline']['mae_ns'],'median_baseline_mae_ns':report['training_median_baseline']['mae_ns'],'actual_violations':int(violations.sum()),'detected':tp,'missed':fn,'false_alarms':fp,'violation_recall':tp/int(violations.sum()) if violations.any() else None,'false_alarm_rate':fp/int((~violations).sum()) if (~violations).any() else None,'fit_seconds':report['fit_seconds']}
        old=json.loads((R/'results/xgboost_v3'/design/'metrics.json').read_text());row['original_v3_mae_ns']=old['xgboost']['mae_ns']
        np.testing.assert_allclose(row['mae_ns'],report['xgboost']['mae_ns'],rtol=1e-6,atol=1e-7)
        rows.append(row)
        enc=joblib.load(folder/'preprocessing.joblib');model=xgb.Booster();model.load_model(folder/'model.ubj');model.set_param({'device':'cuda:0','nthread':4})
        features=test[report['features']]
        def predict(): return model.predict(xgb.DMatrix(enc.transform(features).astype(np.float32),nthread=4))
        for _ in range(5): reloaded=predict()
        assert json.loads(model.save_config())['learner']['generic_param']['device'].startswith('cuda')
        np.testing.assert_allclose(reloaded,pred,rtol=1e-5,atol=1e-5)
        times=[]
        for _ in range(30):
            start=perf_counter();predict();times.append((perf_counter()-start)*1000)
        bench.append({'design':design,'endpoints':len(test),'device':'cuda:0','warmups':5,'repeats':30,'median_batch_ms':float(np.median(times)),'p10_batch_ms':float(np.percentile(times,10)),'p90_batch_ms':float(np.percentile(times,90)),'scope':'encoding + fresh DMatrix + prediction to host; excludes feature extraction and model loading'})
        lo=min(actual.min(),pred.min());hi=max(actual.max(),pred.max());pad=max((hi-lo)*.05,.01);lims=(lo-pad,hi+pad)
        ax.scatter(actual,pred,s=8,alpha=.35);ax.plot(lims,lims,'k--',lw=1);ax.axhline(0,color='grey',lw=.5);ax.axvline(0,color='grey',lw=.5)
        ax.set(xlim=lims,ylim=lims,title=design+(' [development]' if design in {'gcd','jpeg'} else ''),xlabel='Actual slack (ns)',ylabel='Predicted slack (ns)');ax.set_aspect('equal',adjustable='box')
        print(design,'MAE',round(row['mae_ns'],4),'false alarms',fp,flush=True)
    for ax in list(axes.flat)[len(designs):]:ax.set_visible(False)
    (O/'plots').mkdir(exist_ok=True);fig.suptitle('Repaired exploratory predictions — separate scales per design');fig.tight_layout(rect=(0,0,1,.97));fig.savefig(O/'plots/actual_vs_predicted.png',dpi=150);plt.close(fig)
    summary=pd.DataFrame(rows);summary.to_csv(O/'summary.csv',index=False);pd.DataFrame(bench).to_csv(O/'inference_benchmark.csv',index=False)
    aggregates={}
    for scope,subset in [('all_13_exploratory',rows),('excluding_gcd_jpeg_development',[x for x in rows if x['design'] not in {'gcd','jpeg'}])]:
        count=sum(x['endpoints'] for x in subset);nv=sum(x['actual_violations'] for x in subset)
        aggregates[scope]={'designs':len(subset),'endpoints':count,'macro_mae_ns':float(np.mean([x['mae_ns'] for x in subset])),'pooled_mae_ns':sum(x['mae_ns']*x['endpoints'] for x in subset)/count,'pooled_rmse_ns':math.sqrt(sum(x['rmse_ns']**2*x['endpoints'] for x in subset)/count),'actual_violations':nv,'violation_recall':sum(x['detected'] for x in subset)/nv if nv else None,'false_alarms':sum(x['false_alarms'] for x in subset)}
    result={'dataset_sha256':digest,'aggregates':aggregates,'interpretation':'Exploratory whole-design holdouts, training-only encoding. Original v3 uses different netlists, constraints and labels; error differences do not isolate model improvement. Null recall means no actual violations, not perfect detection. No end-to-end STA speedup established.'}
    (O/'aggregate_metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    fig,ax=plt.subplots(figsize=(12,5));positions=np.arange(len(rows));ax.bar(positions-.2,summary.original_v3_mae_ns,.4,label='Original v3 targets');ax.bar(positions+.2,summary.mae_ns,.4,label='Repaired targets');ax.set_xticks(positions,designs,rotation=45,ha='right');ax.set_ylabel('Held-out MAE (ns)');ax.set_title('Exploratory results — different target datasets, not a controlled model comparison');ax.legend();fig.tight_layout();fig.savefig(O/'plots/mae_original_vs_repaired.png',dpi=150);plt.close(fig)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
