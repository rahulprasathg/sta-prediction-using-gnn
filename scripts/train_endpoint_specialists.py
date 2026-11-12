"""CPU holdout evaluation of endpoint-kind specialists and fixed GNN blending."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor
from train_gnn_standardized import score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/endpoint_specialists_v1'
SEEDS = (42, 43, 44)
GNN_WEIGHT = 0.10


def main():
    OUT.mkdir(exist_ok=False)
    source = ROOT / 'data/repaired_v1/endpoints.csv'
    expected = '7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
    data = pd.read_csv(source)
    assert len(data) == 19686 and not data.duplicated(['design','node']).any()
    assert set(data.node_kind) == {'register','output'}
    # Exclude label, endpoint identifiers and the clock identity from all features.
    numeric = data.drop(columns=['design','node','cell_type','node_kind','endpoint_clock','slack_ns'])
    assert all(t.kind in 'biuf' for t in numeric.dtypes)
    params = dict(n_estimators=300, max_depth=4, learning_rate=.05, tree_method='hist',
                  n_jobs=4, random_state=42, objective='reg:squarederror')
    protocol = dict(params=params, gnn_weight=GNN_WEIGHT, seeds=SEEDS, numeric=list(numeric),
                    categorical=['cell_type'], gate='node_kind', target='clock_period_ns - slack_ns',
                    evaluation='Leave one entire design out. Fixed settings; inspected historical holdouts.')
    (OUT/'protocol.json').write_text(json.dumps(protocol,indent=2))
    folds = []
    tables = []
    for design in sorted(data.design.unique()):
        held = data.design == design
        predictions = pd.Series(np.nan,index=data.index[held])
        directory = OUT/design
        directory.mkdir()
        for kind in ('register','output'):
            train = (~held) & (data.node_kind == kind)
            test = held & (data.node_kind == kind)
            assert train.any()
            if not test.any():
                continue
            enc = OneHotEncoder(handle_unknown='ignore',sparse_output=False).fit(data.loc[train,['cell_type']])
            def transform(mask):
                return np.column_stack([enc.transform(data.loc[mask,['cell_type']]),numeric.loc[mask]]).astype(np.float32)
            model = XGBRegressor(**params)
            model.fit(transform(train),(data.clock_period_ns[train]-data.slack_ns[train]).to_numpy(np.float32))
            predictions.loc[test] = data.clock_period_ns[test].to_numpy()-model.predict(transform(test))
            model.save_model(directory/f'{kind}.ubj')
            (directory/f'{kind}_categories.json').write_text(json.dumps(enc.categories_[0].tolist()))
        assert np.isfinite(predictions).all()
        ref = pd.read_csv(ROOT/'results/gnn_boosted_readout_v1'/f'{design}_predictions.csv').set_index('node')
        actual = data.loc[held,['design','node','slack_ns']].copy().set_index('node')
        assert ref.index.is_unique and set(actual.index) == set(ref.index)
        ref = ref.loc[actual.index]
        np.testing.assert_allclose(ref.slack_ns,actual.slack_ns,atol=1e-9,rtol=0)
        actual['specialists'] = predictions.to_numpy()
        actual['endpoint_only'] = ref.endpoint_only
        for seed in SEEDS:
            actual[f'prior_{seed}'] = ref[f'hybrid_{seed}']
            actual[f'blend_{seed}'] = (1-GNN_WEIGHT)*actual.specialists + GNN_WEIGHT*ref[f'hybrid_{seed}']
        actual.to_csv(directory/'predictions.csv')
        tables.append(actual)
        for name in actual.columns[2:]:
            folds.append(dict(design=design,model=name,**score(actual.slack_ns,actual[name])))
    pooled = pd.concat(tables)
    fold_df = pd.DataFrame(folds)
    fold_df.to_csv(OUT/'fold_metrics.csv',index=False)
    results = [dict(model=n,macro_mae_ns=fold_df.loc[fold_df.model==n,'mae_ns'].mean(),
                    **score(pooled.slack_ns,pooled[n])) for n in pooled.columns[2:]]
    (OUT/'results.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results))


if __name__ == '__main__':
    main()
