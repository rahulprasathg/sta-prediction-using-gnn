"""Finish reporting from saved checkpoints after table-writing failure; no fitting."""
from s_output_specialists import *


def finalize():
    protocol=json.loads((OUT/'protocol.json').read_text())
    executed=Path(__file__).with_name('s_output_specialists_executed_v1.py')
    assert digest(executed)==protocol['source_sha256']
    frozen=protocol['frozen_hashes'];assert all(digest(p)==h for p,h in frozen.items())
    graphs=load_graphs();manifest=json.loads((PREVIOUS/'model_manifest.json').read_text())
    raw=pd.read_csv(ROOT/'results/xgboost_jpeg_launch_v1/features.csv').set_index(['design','node'])
    physical,provenance=prepare(graphs);assert provenance==protocol['physical_sources']
    previous=pd.read_csv(PREVIOUS/'predictions.csv');combined=previous.copy()
    accepted=[]
    for n in DESIGNS:
        g=graphs[n];ids=[g['node_ids'][i] for i in g['endpoint_indices']]
        folder=OUT/n;prep=joblib.load(folder/'preprocessing.joblib')
        assert set(prep['train_designs'])==set(graphs)-{n}
        extra=raw.loc[[(n,i) for i in ids],NAMES].to_numpy(np.float32)
        a=np.column_stack([features(g,prep,path_baseline(g)),physical[n],extra])
        mask=np.array([i.startswith('port:') for i in ids])
        clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        model=xgb.Booster();model.load_model(folder/'output_model.ubj');model.set_param({'device':'cuda:0','nthread':4})
        saved=pd.read_csv(folder/'predictions.csv').set_index('node').loc[ids]
        np.testing.assert_allclose(saved.slack_ns,g['target_slack_ns'],rtol=0,atol=1e-9)
        np.testing.assert_allclose(clock[mask]-predict(model,a[mask]),saved.loc[mask,'candidate'],rtol=0,atol=1e-6)
        np.testing.assert_array_equal(saved.loc[~mask,'candidate'],saved.loc[~mask,'selected_slack_ns'])
        report=json.loads((folder/'metrics.json').read_text())
        assert report['new_hits']==int((abs(saved.candidate-saved.slack_ns)<=.1).sum())
        if report['selected']:
            accepted.append(n);sel=combined.design.eq(n)
            combined.loc[sel,'selected_slack_ns']=combined.loc[sel,'node'].map(saved.candidate).to_numpy()
            register_model=manifest['designs'][n]
            manifest['designs'][n]=dict(feature_recipe='output_specialist_with_retained_register_model',
                routing='node_kind == output',register_model=register_model,
                output_model=str(folder/'output_model.ubj'),output_preprocessing=str(folder/'preprocessing.joblib'),
                output_feature_recipe='launch',training_designs=prep['train_designs'],
                sha256={f:digest(folder/f) for f in ['output_model.ubj','preprocessing.joblib','predictions.csv']})
    saved_combined=pd.read_csv(ASSEMBLED/'predictions.csv')
    pd.testing.assert_frame_equal(combined,saved_combined,check_exact=False,atol=1e-12,rtol=0)
    unchanged=~combined.design.isin(accepted)
    np.testing.assert_array_equal(combined.loc[unchanged,'selected_slack_ns'],previous.loc[unchanged,'selected_slack_ns'])
    assert all(digest(p)==h for p,h in frozen.items())
    summary=json.loads((OUT/'summary.json').read_text())
    assert summary['accepted_designs']==accepted
    assert abs(score(combined.slack_ns,combined.selected_slack_ns)['within_100ps_pct']-summary['selected_configuration']['within_100ps_pct'])<1e-12
    table=[dict(design=n,correct=int((abs(p.selected_slack_ns-p.slack_ns)<=.1).sum()),**score(p.slack_ns,p.selected_slack_ns)) for n,p in combined.groupby('design')]
    for f in ['fold_metrics.csv','summary.json','model_manifest.json']:
        assert not (ASSEMBLED/f).exists(),f
    pd.DataFrame(table).to_csv(ASSEMBLED/'fold_metrics.csv',index=False)
    write(ASSEMBLED/'summary.json',summary);write(ASSEMBLED/'model_manifest.json',manifest)
    (ASSEMBLED/'README.md').write_text('# Exploratory output specialist selection\n\n'+manifest['scope']+
        '\n\ns510 improved from 7/13 (53.8462%) to 11/13 (84.6154%); original register model retained and output specialist selected. s386 candidate did not improve and was rejected. All other designs unchanged.\n\nTable-writing error recovered from saved checkpoints with fresh replay; no retraining.\n')
    archive=OUT/'source';archive.mkdir()
    for p in [executed,Path(__file__),Path(__file__).with_name('s_output_specialists.py')]:
        (archive/p.name).write_bytes(p.read_bytes())
    write(OUT/'report_recovery.json',dict(reason='Duplicate endpoints keyword in final table only',retraining=False,
        executed_sha256=digest(executed),corrected_sha256=digest(Path(__file__).with_name('s_output_specialists.py')),
        finalizer_sha256=digest(__file__),checkpoint_replay='passed',protected_artifacts_unchanged=True))
    print(json.dumps(summary,indent=2));print(pd.DataFrame(table).to_string(index=False))


if __name__=='__main__':finalize()
