"""Audit prediction alignment and summarize all v2, v1 and baseline runs."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from gnn_data import EXPECTED_SHA
from train_gnn import ROOT, metrics, sha


def main():
    dataset = ROOT / 'data/repaired_v1/endpoints.csv'
    assert sha(dataset) == EXPECTED_SHA
    truth = pd.read_csv(dataset, float_precision='round_trip')
    assert not truth.duplicated(['design', 'node']).any()
    designs = sorted(truth.design.unique())
    root = ROOT / 'results/gnn_validated_v2'
    selections = {}
    for design in designs:
        selection = json.loads((root/design/'selection.json').read_text())
        scores = {int(k): v for k,v in selection['macro_mae_by_epoch'].items()}
        assert selection['selected_epochs'] == min(scores, key=lambda k: (scores[k], k))
        assert all(design not in h['train_designs']+h['validation_designs']
                   for h in selection['history'])
        selections[design] = selection['selected_epochs']
    records, aggregates = [], []
    for seed in (42,43,44):
        for model in ('gnn_v1','gnn_v2','xgboost'):
            errors, maes = [], []
            for design in designs:
                actual = truth[truth.design == design].set_index('node').sort_index()
                if model == 'gnn_v1':
                    folder = ROOT/f'results/gnn_repaired_v1/seed_{seed}'/design
                elif model == 'gnn_v2':
                    folder = root/design/f'seed_{seed}'
                else:
                    folder = ROOT/'results/xgboost_residual_v1'/design
                report = json.loads((folder/'metrics.json').read_text())
                if model == 'gnn_v2':
                    assert report['provenance']['dataset_sha256'] == EXPECTED_SHA
                    assert report['epochs'] == selections[design]
                    assert report['seed'] == seed
                else:
                    assert report['dataset_sha256'] == EXPECTED_SHA
                assert sorted(report['train_designs']) == sorted(set(designs)-{design})
                frame = pd.read_csv(folder/'predictions.csv', float_precision='round_trip')
                assert not frame.duplicated(['design','node']).any()
                assert set(frame.design) == {design} and set(frame.node) == set(actual.index)
                frame = frame.set_index('node').loc[actual.index]
                np.testing.assert_allclose(frame.slack_ns, actual.slack_ns, rtol=0, atol=1e-9)
                predicted = frame.predicted_slack_ns.to_numpy()
                assert np.isfinite(predicted).all()
                m = metrics(actual.slack_ns.to_numpy(), predicted)
                reported = report['xgboost' if model == 'xgboost' else 'gnn']
                for key in ('mae_ns','rmse_ns'):
                    np.testing.assert_allclose(m[key],reported[key],rtol=1e-7,atol=1e-9)
                records.append(dict(seed=seed,model=model,design=design,**m))
                errors.append(predicted-actual.slack_ns.to_numpy())
                maes.append(m['mae_ns'])
            error = np.concatenate(errors)
            assert len(error)==19686
            aggregates.append(dict(seed=seed,model=model,macro_mae_ns=float(np.mean(maes)),
                                   pooled_mae_ns=float(np.abs(error).mean()),
                                   pooled_rmse_ns=float(np.sqrt(np.mean(error**2)))))
    out = root/'comparison'
    out.mkdir(exist_ok=True)
    folds, aggregate = pd.DataFrame(records), pd.DataFrame(aggregates)
    folds.to_csv(out/'fold_metrics.csv',index=False)
    aggregate.to_csv(out/'aggregate_metrics.csv',index=False)
    design_table = folds.groupby(['design','model']).mae_ns.agg(['mean','std']).unstack('model')
    design_table.to_csv(out/'per_design.csv')
    grouped = aggregate.groupby('model')[['macro_mae_ns','pooled_mae_ns','pooled_rmse_ns']]
    report = dict(dataset_sha256=EXPECTED_SHA,selected_epochs=selections,
                  aggregate_mean=grouped.mean().to_dict('index'),
                  aggregate_sample_sd=grouped.std().to_dict('index'),
                  checks='All 39 v2, 39 v1 and 13 distinct baseline prediction sets aligned',
                  baseline_note='XGBoost rows repeat the same fixed models across seeds',
                  scope='Exploratory nested validation, not a new untouched test set')
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(report,indent=2))
    print(design_table.to_string())


if __name__ == '__main__':
    main()
