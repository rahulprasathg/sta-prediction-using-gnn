"""Fixed paired GPU XGBoost ablation: structural path baseline versus pin-load features.

Only netlist connectivity and Liberty scalar attributes feed new features.
No STA timing reports, labels, or fitted model outputs enter feature extraction.
"""
import argparse
import os
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import re
import sys
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
from parse_netlist import parse_cells, parse_aliases, UnionFind
from gnn_data import load_graphs, fit_preprocessing, tensorize, EXPECTED_SHA

LIB = Path(os.environ.get('FYP_LIBERTY', str(Path.home() / 'OpenSTA/test/nangate45/Nangate45_typ.lib')))
FEATURE_NAMES = ['endpoint_data_cap_ff', 'endpoint_drive_strength', 'endpoint_pin_load_ff',
                 'driver_pin_load_max_ff', 'path_pin_load_sum_ff', 'path_load_per_drive_sum',
                 'path_log_load_per_drive_sum', 'cone_pin_load_max_ff']

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def groups(text, keyword):
    """Read balanced Liberty groups, ignoring braces inside quoted strings."""
    pattern = re.compile(r'\b'+keyword+r'\s*\(\s*([^()]*)\)\s*\{')
    pos = 0
    while (match := pattern.search(text, pos)):
        start = match.end(); depth = 1; quote = False; escaped = False; i = start
        while depth and i < len(text):
            char = text[i]
            if escaped:
                escaped = False
            elif char == '\\' and quote:
                escaped = True
            elif char == '"':
                quote = not quote
            elif not quote:
                depth += (char == '{') - (char == '}')
            i += 1
        if depth:
            raise ValueError('Unbalanced Liberty group')
        yield match.group(1).strip().strip('"'), text[start:i-1]
        pos = i

def read_liberty(path):
    text = re.sub(r'/\*.*?\*/', '', Path(path).read_text(), flags=re.S)
    assert re.search(r'capacitive_load_unit\s*\(\s*1\s*,\s*ff\s*\)', text)
    cells = {}
    for name, body in groups(text, 'cell'):
        drive = re.search(r'\bdrive_strength\s*:\s*([\d.eE+-]+)', body)
        assert drive, name
        pins = {}
        for pin, content in groups(body, 'pin'):
            direction = re.search(r'\bdirection\s*:\s*(\w+)', content)
            assert direction, (name, pin)
            cap = re.search(r'\bcapacitance\s*:\s*([\d.eE+-]+)', content)
            if direction[1] == 'input':
                assert cap, (name, pin)
            pins[pin] = dict(direction=direction[1], cap=float(cap[1]) if cap else 0.)
        assert name not in cells
        cells[name] = dict(drive=float(drive[1]), pins=pins)
    assert len(cells) > 100
    return cells

def propagate(graph, costs, maximum=False):
    size = len(graph['node_ids']); registers = set(graph['register_indices'])
    successors = [[] for _ in range(size)]; degree = np.zeros(size, dtype=int)
    for source, dest in graph['edges']:
        if dest not in registers:
            successors[source].append(dest); degree[dest] += 1
    values = np.zeros_like(costs)
    queue = deque(np.flatnonzero(degree == 0)); seen = 0
    while queue:
        source = queue.popleft(); seen += 1
        message = np.maximum(values[source], costs[source]) if maximum else values[source]+costs[source]
        for dest in successors[source]:
            values[dest] = np.maximum(values[dest], message)
            degree[dest] -= 1
            if degree[dest] == 0:
                queue.append(dest)
    assert seen == size, 'Combinational cycle'
    captured = values.copy()
    for source, dest in graph['edges']:
        if dest in registers:
            message = np.maximum(values[source], costs[source]) if maximum else values[source]+costs[source]
            captured[dest] = np.maximum(captured[dest], message)
    return captured

def path_baseline(graph):
    names = [r[graph['categorical_names'].index('cell_type')] for r in graph['node_categories']]
    strength = np.array([int(s) if s.isdigit() else 1 for s in (c.rsplit('_X',1)[-1] for c in names)])
    fanout = np.zeros(len(names))
    for source, _ in graph['edges']:
        fanout[source] += 1
    costs = np.column_stack([np.log1p(fanout/strength), 1+fanout/strength])
    return propagate(graph, costs)[graph['endpoint_indices']].astype(np.float32)

def pin_features(graph, text, library, output_load=3.898636):
    cells = parse_cells(text); aliases = parse_aliases(text); uf = UnionFind()
    for a, b in aliases:
        uf.union(a,b)
    by_name = {c['name']:c for c in cells}
    assert len(by_name) == len(cells)
    ids = graph['node_ids']; index = {name:i for i,name in enumerate(ids)}
    outputs = [name for name in ids if name.startswith('port:')]
    assert set(ids) == set(by_name) | set(outputs), 'Netlist/graph mismatch'
    loads = defaultdict(float)
    # Count each actual load PIN, not just unique successor cells.
    for cell in cells:
        info = library[cell['type']]
        for pin, net in cell['pins'].items():
            pinfo = info['pins'][pin]
            if pinfo['direction'] == 'input':
                loads[uf.find(net)] += pinfo['cap']
    for output in outputs:
        loads[uf.find(output[5:])] += output_load
    cap = np.zeros(len(ids)); drive = np.zeros(len(ids)); load = np.zeros(len(ids))
    registers = set(graph['register_indices'])
    for name, cell in by_name.items():
        i = index[name]; info = library[cell['type']]; drive[i] = info['drive']
        assert drive[i] > 0
        cap[i] = sum(p['cap'] for pin,p in info['pins'].items()
                     if p['direction']=='input' and (i not in registers or pin=='D'))
        load[i] = max((loads[uf.find(net)] for pin,net in cell['pins'].items()
                       if info['pins'][pin]['direction']=='output'), default=0.)
    drivers = np.zeros(len(ids))
    for source,dest in graph['edges']:
        drivers[dest] = max(drivers[dest], load[source])
    normalized = load/np.maximum(drive,1.)
    sums = propagate(graph, np.column_stack([load,normalized,np.log1p(normalized)]))
    maxima = propagate(graph, load[:,None], maximum=True)
    all_features = np.column_stack([cap, drive, load, drivers, sums, maxima])
    result = all_features[graph['endpoint_indices']].astype(np.float32)
    assert result.shape == (len(graph['endpoint_indices']),len(FEATURE_NAMES))
    assert np.isfinite(result).all() and (result >= 0).all()
    return result

def tests(library):
    np.testing.assert_allclose(library['AND2_X1']['pins']['A1']['cap'], .918145)
    g=dict(node_ids=['a','b','r','z'],edges=[[0,1],[1,2],[2,3]],register_indices=[2],endpoint_indices=[2,3])
    np.testing.assert_allclose(propagate(g,np.ones((4,1)))[[2,3]],[[2],[1]])
    changed=np.array([[100.],[100.],[1.],[1.]])
    np.testing.assert_allclose(propagate(g,changed)[[2,3]],[[200],[1]])
    lib={'BUF_X1':dict(drive=1,pins={'A':dict(direction='input',cap=2.),'Z':dict(direction='output',cap=0.)}),
         'AND2_X1':dict(drive=1,pins={'A1':dict(direction='input',cap=3.),'A2':dict(direction='input',cap=5.),'ZN':dict(direction='output',cap=0.)})}
    net='wire n;\nwire alias_n;\nassign alias_n = n;\nBUF_X1 a (.A(inp), .Z(n));\nAND2_X1 b (.A1(n), .A2(alias_n), .ZN(out));'
    small=dict(node_ids=['a','b','port:out'],edges=[[0,1],[1,2]],register_indices=[],endpoint_indices=[0,1,2])
    result=pin_features(small,net,lib,4.)
    np.testing.assert_allclose(result[:,2],[8.,4.,0.])
    small['target_slack_ns']=[float('nan')]*3
    np.testing.assert_array_equal(result,pin_features(small,net,lib,4.))
    print('PASS: Liberty scalar, pin multiplicity, alias, output load, label independence and register-boundary tests',flush=True)

def score(actual,pred):
    error=np.asarray(pred)-np.asarray(actual)
    assert np.isfinite(error).all()
    return dict(endpoints=len(error), within_100ps_pct=float(100*np.mean(np.abs(error)<=.1)),
                mae_ns=float(np.abs(error).mean()),rmse_ns=float(np.sqrt(np.mean(error**2))))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    library=read_liberty(LIB); tests(library)
    if args.check_only:
        return
    assert torch.cuda.is_available(), 'Local CUDA required'
    torch.set_num_threads(4)
    out=args.output; out.mkdir(parents=True,exist_ok=False)
    params=dict(n_estimators=300,max_depth=4,learning_rate=.05,tree_method='hist',device='cuda:0',
                random_state=42,n_jobs=4,objective='reg:squarederror')
    manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text())
    protocol=dict(dataset_sha256=EXPECTED_SHA,liberty_sha256=digest(LIB),params=params,
                  features=FEATURE_NAMES,profile_output_pin_load_ff=3.898636,
                  comparison='paired GPU baseline and augmented model; all 13 outer designs; one fixed ablation; no hyperparameter selection or early stopping',
                  limitations='Pin-only loads omit wire capacitance. Multiple cell output loads reduced by max. No actual slew or STA timing used. Exploratory previously inspected holdouts.',
                  source_hashes={p.name:digest(p) for p in [Path(__file__),ROOT/'scripts/gnn_data.py',ROOT/'scripts/parse_netlist.py']},
                  versions=dict(xgboost=xgb.__version__,numpy=np.__version__),gpu=torch.cuda.get_device_name(0))
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    graphs=load_graphs(); extra={}; base={}; feature_tables=[]
    for design,g in graphs.items():
        record=manifest['designs'][design]; path=Path(record['sources']['netlist'])
        assert digest(path)==record['sha256']['netlist']
        extra[design]=pin_features(g,path.read_text(),library); base[design]=path_baseline(g)
        f=pd.DataFrame(extra[design],columns=FEATURE_NAMES)
        f.insert(0,'node',[g['node_ids'][i] for i in g['endpoint_indices']]); f.insert(0,'design',design)
        feature_tables.append(f)
        print(f'Features checked: {design}',flush=True)
    pd.concat(feature_tables).to_csv(out/'pinload_features.csv',index=False)
    all_predictions=[]; fold_metrics=[]
    for design in sorted(graphs):
        train=sorted(set(graphs)-{design}); prep=fit_preprocessing(graphs,train)
        order=train+[design]; batches=[tensorize(graphs[n],prep) for n in order]
        arrays=[np.column_stack([b['inputs']['x'][b['inputs']['endpoint_indices']].numpy(),
                 b['inputs']['endpoint_constraints'].numpy(),base[n]]) for b,n in zip(batches,order)]
        targets=np.concatenate([b['target_residual'].numpy() for b in batches[:-1]])
        folder=out/design; folder.mkdir(); joblib.dump(prep,folder/'preprocessing.joblib')
        test=batches[-1]
        predictions=pd.DataFrame(dict(design=design,node=test['endpoint_names'],slack_ns=test['slack_ns']))
        for variant in ['baseline','pinload']:
            xs=arrays if variant=='baseline' else [np.column_stack([x,extra[n]]) for x,n in zip(arrays,order)]
            model=xgb.XGBRegressor(**params); begin=perf_counter(); model.fit(np.concatenate(xs[:-1]),targets)
            device=json.loads(model.get_booster().save_config())['learner']['generic_param']['device']
            assert device.startswith('cuda')
            prediction=model.get_booster().predict(xgb.DMatrix(xs[-1],nthread=4))
            model.save_model(folder/f'{variant}.ubj')
            loaded=xgb.Booster(); loaded.load_model(folder/f'{variant}.ubj')
            np.testing.assert_allclose(prediction,loaded.predict(xgb.DMatrix(xs[-1],nthread=4)),rtol=1e-6,atol=1e-6)
            predictions[variant]=test['clock_period_ns']-prediction
            row=dict(design=design,model=variant,**score(test['slack_ns'],predictions[variant]),fit_and_replay_seconds=perf_counter()-begin)
            fold_metrics.append(row)
            print(json.dumps(row),flush=True)
        predictions.to_csv(folder/'predictions.csv',index=False)
        (folder/'metrics.json').write_text(json.dumps(fold_metrics[-2:],indent=2))
        all_predictions.append(predictions)
    pooled=pd.concat(all_predictions,ignore_index=True)
    labels=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv')
    joined=labels.merge(pooled,on=['design','node'],validate='one_to_one',suffixes=('','_saved'))
    assert len(joined)==len(labels)==19686
    np.testing.assert_allclose(joined.slack_ns,joined.slack_ns_saved,rtol=0,atol=1e-9)
    metrics=pd.DataFrame(fold_metrics);metrics.to_csv(out/'fold_metrics.csv',index=False)
    summary={variant:dict(**score(pooled.slack_ns,pooled[variant]),macro_mae_ns=float(metrics.loc[metrics.model==variant,'mae_ns'].mean())) for variant in ['baseline','pinload']}
    summary['paired_hits']=dict(gained=int(((joined.baseline-joined.slack_ns).abs().gt(.1)&(joined.pinload-joined.slack_ns).abs().le(.1)).sum()),
                               lost=int(((joined.baseline-joined.slack_ns).abs().le(.1)&(joined.pinload-joined.slack_ns).abs().gt(.1)).sum()))
    summary['audit']='all 26 checkpoints replayed; all endpoint labels aligned; CUDA verified; single fixed ablation'
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__':
    main()
