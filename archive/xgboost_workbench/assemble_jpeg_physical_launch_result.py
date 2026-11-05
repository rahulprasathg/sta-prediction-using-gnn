"""Audit the JPEG candidate against v3; retain all other design predictions."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from xgboost_pinload_experiment import ROOT,digest,score,EXPECTED_SHA


def write(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False))


def main():
    old=ROOT/'results/xgboost_protected_designs_v4'
    candidate=ROOT/'results/xgboost_jpeg_physical_launch_v1'
    out=ROOT/'results/xgboost_protected_designs_v5'
    assert not out.exists()
    manifest=json.loads((old/'model_manifest.json').read_text())
    def check_record(m):
        if 'register_model' in m:
            check_record(m['register_model']);folder=Path(m['output_model']).parent
        else:folder=Path(m['model']).parent
        for f,h in m['sha256'].items():assert digest(folder/f)==h,(folder,f)
    for m in manifest['designs'].values():check_record(m)
    protocol=json.loads((candidate/'protocol.json').read_text())
    assert protocol['test_design']=='jpeg' and 'jpeg' not in protocol['train_designs'] and len(protocol['train_designs'])==12
    prep=joblib.load(candidate/'preprocessing.joblib');assert prep['train_designs']==protocol['train_designs']
    result=json.loads((candidate/'summary.json').read_text());assert result['checkpoint_replay']=='passed'
    assert all(digest(p)==h for p,h in protocol['frozen_artifact_hashes'].items())
    assert digest(ROOT/'data/repaired_v1/endpoints.csv')==EXPECTED_SHA
    p=pd.read_csv(old/'predictions.csv');q=pd.read_csv(candidate/'predictions.csv')
    assert len(p)==19686 and not p.duplicated(['design','node']).any()
    assert len(q)==4403 and set(q.design)=={'jpeg'} and not q.node.duplicated().any()
    selected=p.design.eq('jpeg');baseline=p.loc[selected].set_index('node')
    assert set(q.node)==set(baseline.index);q=q.set_index('node').loc[baseline.index]
    np.testing.assert_allclose(q.slack_ns,baseline.slack_ns,rtol=0,atol=1e-9)
    np.testing.assert_allclose(q.baseline,baseline.selected_slack_ns,rtol=0,atol=1e-12)
    old_hits=int((abs(baseline.selected_slack_ns-baseline.slack_ns)<=.1).sum())
    new_hits=int((abs(q.candidate-q.slack_ns)<=.1).sum());assert old_hits==1893
    hypothetical=p.copy();hypothetical.loc[selected,'selected_slack_ns']=q.candidate.to_numpy()
    np.testing.assert_array_equal(hypothetical.loc[~selected,'selected_slack_ns'],p.loc[~selected,'selected_slack_ns'])
    keep=new_hits>old_hits;retained=hypothetical if keep else p
    summary=dict(jpeg_previous=score(baseline.slack_ns,baseline.selected_slack_ns),jpeg_candidate=score(q.slack_ns,q.candidate),
        jpeg_previous_hits=old_hits,jpeg_candidate_hits=new_hits,net_correct_endpoints=new_hits-old_hits,
        overall_previous=score(p.slack_ns,p.selected_slack_ns),overall_candidate=score(hypothetical.slack_ns,hypothetical.selected_slack_ns),
        overall_retained=score(retained.slack_ns,retained.selected_slack_ns),selected=keep,
        all_other_design_predictions_unchanged=True,evaluation='JPEG excluded from training; unchanged 19,686-endpoint comparison.',scope=manifest['scope'])
    write(candidate/'combined_evaluation.json',summary)
    rows=[]
    for n,group in retained.groupby('design'):
        old_group=p[p.design==n]
        rows.append(dict(design=n,endpoints=len(group),before_pct=score(old_group.slack_ns,old_group.selected_slack_ns)['within_100ps_pct'],
            after_pct=score(group.slack_ns,group.selected_slack_ns)['within_100ps_pct'],correct=int((abs(group.slack_ns-group.selected_slack_ns)<=.1).sum())))
    pd.DataFrame(rows).to_csv(candidate/'all_design_comparison.csv',index=False)
    if keep:
        manifest['designs']['jpeg']=dict(model=str(candidate/'model.ubj'),preprocessing=str(candidate/'preprocessing.joblib'),
            feature_recipe='launch',prediction_column='candidate',training_designs=prep['train_designs'],
            sha256={f:digest(candidate/f) for f in ('model.ubj','preprocessing.joblib','predictions.csv')})
        out.mkdir();retained.to_csv(out/'predictions.csv',index=False)
        pd.DataFrame(rows).to_csv(out/'fold_metrics.csv',index=False)
        write(out/'model_manifest.json',manifest);write(out/'summary.json',summary)
        (out/'README.md').write_text('# JPEG launch-feature selection\n\n'+manifest['scope']+'\n\nOnly JPEG updated; all other design predictions unchanged. JPEG excluded from fitting.\n')
    archive=candidate/'source';archive.mkdir()
    for src in [Path(__file__),Path(__file__).with_name('jpeg_physical_launch_candidate.py')]:
        (archive/src.name).write_bytes(src.read_bytes())
    print(json.dumps(summary,indent=2));print(pd.DataFrame(rows).to_string(index=False))


if __name__=='__main__':main()
