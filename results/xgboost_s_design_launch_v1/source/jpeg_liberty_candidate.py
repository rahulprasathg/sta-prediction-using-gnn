"""One fixed JPEG holdout experiment; immutable controls; no STA-derived inputs."""
import json
import re
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb

from xgboost_pinload_experiment import (
    ROOT, LIB, digest, groups, read_liberty, parse_cells, pin_features,
    propagate, load_graphs, fit_preprocessing, path_baseline, score, EXPECTED_SHA,
)
from xgboost_physical_features import read_spef
from xgboost_oof_correction import features, predict, BASE

OUT = ROOT / 'results/xgboost_jpeg_liberty_v1'
SLEW_NS = .02  # Fixed feature approximation, not a measured input transition.
NAMES = ['liberty_path_delay_ns', 'liberty_rc_path_delay_ns',
         'liberty_cone_max_cell_delay_ns', 'liberty_driver_delay_ns']


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False))


def read_tables():
    text = re.sub(r'/\*.*?\*/', '', LIB.read_text(), flags=re.S)
    assert re.search(r'time_unit\s*:\s*"1ns"', text)
    templates = dict(groups(text, 'lu_table_template'))
    tables = {}
    for cell, body in groups(text, 'cell'):
        result = []
        for _, pinbody in groups(body, 'pin'):
            if not re.search(r'direction\s*:\s*output', pinbody):
                continue
            for _, timing in groups(pinbody, 'timing'):
                kind = re.search(r'timing_type\s*:\s*(\w+)', timing)
                if kind and kind[1] not in ('combinational', 'rising_edge', 'falling_edge'):
                    continue  # Do not count asynchronous clear/preset arcs.
                for keyword in ('cell_rise', 'cell_fall'):
                    for template, table in groups(timing, keyword):
                        assert re.search(r'variable_1\s*:\s*input_net_transition', templates[template])
                        assert re.search(r'variable_2\s*:\s*total_output_net_capacitance', templates[template])
                        a = np.fromstring(re.search(r'index_1\s*\(\s*"([^"]+)"', table)[1], sep=',')
                        b = np.fromstring(re.search(r'index_2\s*\(\s*"([^"]+)"', table)[1], sep=',')
                        values = re.search(r'values\s*\((.*?)\)\s*;', table, re.S)[1]
                        z = np.array([np.fromstring(row, sep=',') for row in re.findall(r'"([^"]+)"', values)])
                        assert z.shape == (len(a), len(b)) and np.isfinite(z).all()
                        assert (np.diff(a) > 0).all() and (np.diff(b) > 0).all()
                        result.append((a, b, z))
        tables[cell] = result
    return tables


def lookup(table, slew, load):
    a, b, z = table
    # Bilinear interpolation; saturate at characterized boundaries, record this limitation.
    rows = np.array([np.interp(slew, a, z[:, j]) for j in range(len(b))])
    return np.interp(load, b, rows)


def extract(g, text, lib, tables, spef):
    ids = g['node_ids']; size = len(ids); index = {n: i for i, n in enumerate(ids)}
    cells = parse_cells(text)
    assert set(ids) == {c['name'] for c in cells} | {n for n in ids if n.startswith('port:')}
    loads = pin_features({**g, 'endpoint_indices': list(range(size))}, text, lib)[:, 2].astype(float)
    wire = np.zeros(size); resistance = np.zeros(size)
    by_type = {}
    for c in cells:
        i = index[c['name']]; by_type.setdefault(c['type'], []).append(i)
        vals = [spef[c['name'] + ':' + p] for p in c['pins'] if c['name'] + ':' + p in spef]
        if vals:
            wire[i] = max(v[0] for v in vals); resistance[i] = max(v[1] for v in vals)
    total = loads + wire
    delay = np.zeros(size); clipped = 0; tested = 0
    for typ, indices in by_type.items():
        assert tables[typ], typ
        val = total[indices]
        delay[indices] = np.maximum(0, np.max([lookup(t, SLEW_NS, val) for t in tables[typ]], axis=0))
        low = max(t[1][0] for t in tables[typ]); high = min(t[1][-1] for t in tables[typ])
        clipped += int(((val < low) | (val > high)).sum()); tested += len(indices)
    rc = resistance * total / 1000.  # Lumped proxy, not distributed Elmore timing.
    paths = propagate(g, np.column_stack([delay, delay + rc]))
    maximum = propagate(g, delay[:, None], maximum=True)
    drivers = np.zeros(size)
    for s, t in g['edges']:
        drivers[t] = max(drivers[t], delay[s])
    result = np.column_stack([paths, maximum, drivers])[g['endpoint_indices']].astype(np.float32)
    assert result.shape == (len(g['endpoint_indices']), len(NAMES)) and np.isfinite(result).all()
    return result, dict(cells=tested, cells_outside_at_least_one_table_load_range=clipped)


def tests(tables):
    table = (np.array([0., 1.]), np.array([0., 2.]), np.array([[0., 2.], [2., 4.]]))
    np.testing.assert_allclose(lookup(table, .5, np.array([1., 4.])), [2., 3.])
    for t in tables['AND2_X1']:
        np.testing.assert_allclose(lookup(t, t[0][2], t[1]), t[2][2], rtol=0, atol=1e-12)
    g = dict(node_ids=['a', 'r', 'z'], register_indices=[1], edges=[[0, 1], [1, 2]])
    np.testing.assert_allclose(propagate(g, np.array([[10.], [2.], [0.]])), [[0.], [10.], [2.]])
    print('PASS: interpolation, table grid replay and register boundary', flush=True)


def main():
    start = perf_counter()
    assert torch.cuda.is_available(); torch.set_num_threads(4)
    graphs = load_graphs(); train = sorted(set(graphs) - {'jpeg'})
    controls = [p for n in ('gcd', 'fifo', 'jpeg')
                for base in ('xgboost_physical_full_v1', 'xgboost_pinload_v1')
                for p in (ROOT / 'results' / base / n).iterdir() if p.is_file()]
    frozen = {str(p): digest(p) for p in controls}
    sources = json.loads((ROOT / 'results/xgboost_physical_full_v1/protocol.json').read_text())['physical']
    manifest = json.loads((ROOT / 'data/repaired_v1/manifest.json').read_text())
    assert digest(LIB) == sources['liberty_sha256']
    lib = read_liberty(LIB); tables = read_tables(); tests(tables)
    OUT.mkdir(exist_ok=False)
    write(OUT / 'protocol.json', dict(test_design='jpeg', train_designs=train, params=BASE,
        feature_names=NAMES, fixed_slew_ns=SLEW_NS, dataset_sha256=EXPECTED_SHA,
        sources=sources, frozen_controls=frozen, source_hashes={p.name:digest(p) for p in
        [Path(__file__),Path(__file__).with_name('xgboost_pinload_experiment.py'),
         Path(__file__).with_name('xgboost_physical_features.py'),Path(__file__).with_name('xgboost_oof_correction.py'),ROOT/'scripts/gnn_data.py']},
        selection='One prespecified candidate; no hyperparameter search, early stopping, or JPEG label fitting. No model promotion.',
        limitations='Exploratory repeatedly inspected JPEG holdout. Fixed slew, max over cell arcs/outputs, clipped LUT loads, lumped RC, no polarity or clock-domain propagation; features are proxies, not STA. No timing reports or labels used in feature extraction.',
        gpu=torch.cuda.get_device_name(0), xgboost_version=xgb.__version__))
    extra = {}; paths = {}; coverage = {}; frames = []
    for n, full in graphs.items():
        # An allowlist keeps all labels, endpoint constraints and STA diagnostics out of extraction.
        g = {k: full[k] for k in ('node_ids', 'edges', 'register_indices', 'endpoint_indices')}
        net = Path(manifest['designs'][n]['sources']['netlist']); src = sources['sources'][n]
        assert digest(net) == src['netlist_sha256'] == manifest['designs'][n]['sha256']['netlist']
        spef = Path(src['spef']); assert digest(spef) == src['spef_sha256']
        extra[n], coverage[n] = extract(g, net.read_text(), lib, tables, read_spef(spef))
        paths[n] = path_baseline(full)
        f = pd.DataFrame(extra[n], columns=NAMES)
        f.insert(0, 'node', [g['node_ids'][i] for i in g['endpoint_indices']]); f.insert(0, 'design', n); frames.append(f)
        print('Features:', n, coverage[n], flush=True)
    pd.concat(frames, ignore_index=True).to_csv(OUT / 'features.csv', index=False)
    write(OUT / 'table_coverage.json', coverage)
    prep = fit_preprocessing({n: graphs[n] for n in train}, train)
    assert set(prep['train_designs']) == set(train)
    arrays = {n: np.column_stack([features(g, prep, paths[n]), extra[n]]) for n,g in graphs.items()}
    targets = []
    for n in train:
        g = graphs[n]; clock = np.asarray(g['endpoint_constraints'])[:, g['constraint_names'].index('clock_period_ns')]
        targets.append((clock - np.asarray(g['target_slack_ns'])).astype(np.float32))
    model = xgb.XGBRegressor(**BASE)
    model.fit(np.concatenate([arrays[n] for n in train]), np.concatenate(targets))
    assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
    model.save_model(OUT / 'model.ubj'); joblib.dump(prep, OUT / 'preprocessing.joblib')
    residual = predict(model.get_booster(), arrays['jpeg'])
    replay = xgb.Booster(); replay.load_model(OUT / 'model.ubj'); replay.set_param({'device':'cuda:0'})
    np.testing.assert_allclose(residual, predict(replay, arrays['jpeg']), rtol=0, atol=1e-6)
    g = graphs['jpeg']; ids = [g['node_ids'][i] for i in g['endpoint_indices']]
    clock = np.asarray(g['endpoint_constraints'])[:, g['constraint_names'].index('clock_period_ns')]
    saved = pd.read_csv(ROOT / 'results/xgboost_physical_full_v1/jpeg/predictions.csv').set_index('node')
    assert saved.index.is_unique and set(saved.index) == set(ids)
    saved = saved.loc[ids]; np.testing.assert_allclose(saved.slack_ns, g['target_slack_ns'], rtol=0, atol=1e-9)
    saved['candidate'] = clock - residual; saved.reset_index().to_csv(OUT / 'predictions.csv', index=False)
    assert all(digest(p) == value for p,value in frozen.items()), 'Protected artifact changed'
    old_ok = abs(saved.baseline - saved.slack_ns) <= .1; new_ok = abs(saved.candidate - saved.slack_ns) <= .1
    summary = {m:score(saved.slack_ns, saved[m]) for m in ('baseline','physical','candidate')}
    summary.update(gained=int((~old_ok & new_ok).sum()),lost=int((old_ok & ~new_ok).sum()),
        gcd_fifo_and_original_checkpoints_unchanged=True, saved_checkpoint_replay='passed',
        elapsed_seconds=perf_counter()-start, promoted=False)
    write(OUT / 'summary.json', summary); print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
