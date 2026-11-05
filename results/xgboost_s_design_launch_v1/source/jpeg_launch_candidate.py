"""Fixed JPEG holdout: clock-compatible PI and register path features."""
import json
import re
from collections import deque
from fnmatch import fnmatchcase
from pathlib import Path
from time import perf_counter
import joblib
import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from jpeg_liberty_candidate import read_tables, lookup, SLEW_NS, tests, write
from xgboost_pinload_experiment import (ROOT, LIB, digest, read_liberty, parse_cells,
    parse_aliases, UnionFind, pin_features, load_graphs, fit_preprocessing,
    path_baseline, score, EXPECTED_SHA)
from xgboost_physical_features import read_spef
from xgboost_oof_correction import BASE, features, predict
from extract_constraint_features import configuration
from parse_netlist import OUTPUT_PINS

OUT = ROOT / 'results/xgboost_jpeg_launch_v1'
NAMES = ['pi_reachable', 'reg_reachable', 'pi_delay_ns', 'pi_load_drive_sum',
         'pi_depth', 'reg_delay_ns', 'reg_load_drive_sum', 'reg_depth',
         'pi_budgeted_delay_ns', 'max_launch_delay_ns', 'pi_minus_reg_delay_ns']


def propagate_launch(g, costs, pi_seeds, reg_domains, domain_count):
    """Return arrivals at endpoints; registers launch independently of input cones."""
    size = len(g['node_ids']); regs = set(g['register_indices'])
    incoming = np.full((size, domain_count, 2, costs.shape[1]), -np.inf)
    for i, domains in pi_seeds.items():
        for d in domains:
            incoming[i, d, 0] = 0.
    parents = [[] for _ in range(size)]; successors = [[] for _ in range(size)]
    degree = np.zeros(size, dtype=int)
    for s, t in g['edges']:
        parents[t].append(s)
        if t not in regs:
            successors[s].append(t); degree[t] += 1
    queue = deque(np.flatnonzero(degree == 0)); seen = 0
    outputs = np.full_like(incoming, -np.inf)
    while queue:
        s = queue.popleft(); seen += 1
        if s in regs:
            outputs[s, reg_domains[s], 1] = costs[s]
        else:
            outputs[s] = incoming[s] + costs[s]
        for t in successors[s]:
            incoming[t] = np.maximum(incoming[t], outputs[s])
            degree[t] -= 1
            if degree[t] == 0:
                queue.append(t)
    assert seen == size, 'Combinational cycle'
    for t in regs:
        for s in parents[t]:
            incoming[t] = np.maximum(incoming[t], outputs[s])
    return incoming


def launch_tests():
    g = dict(node_ids=['a', 'r', 'b', 'out'], register_indices=[1],
             edges=[[0, 1], [1, 2], [2, 3]])
    costs = np.array([[10.], [2.], [3.], [0.]])
    a = propagate_launch(g, costs, {0: {0}}, {1: 1}, 2)
    assert a[1, 0, 0, 0] == 10 and a[3, 1, 1, 0] == 5
    assert np.isneginf(a[3, 0, 0, 0]) and np.isneginf(a[3, 0, 1, 0])
    costs[0] = 1000
    b = propagate_launch(g, costs, {0: {0}}, {1: 1}, 2)
    assert b[1, 0, 0, 0] == 1000 and b[3, 1, 1, 0] == 5
    print('PASS: launch separation, register boundary and clock-domain isolation', flush=True)


def extract(design, g, text, sdc, constraints, lib, tables, spef):
    clocks, _, budget, _ = configuration(design); domains = {c:i for i,c in enumerate(clocks)}
    cells = parse_cells(text); uf = UnionFind()
    for a, b in parse_aliases(text):
        uf.union(a,b)
    ports = []
    for hi, lo, name in re.findall(r'^\s*input\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;',text,re.M):
        ports.extend([f'{name}[{i}]' for i in range(min(int(hi),int(lo)),max(int(hi),int(lo))+1)] if hi else [name])
    commands = re.sub(r'#[^\n]*','',sdc).replace('\\\n',' ')
    excluded = set(clocks)
    for p in re.findall(r'set_false_path\s+-from\s+\[get_ports\s+([^\]]+)\]',commands):
        excluded.update(n for n in ports if any(n == pat or fnmatchcase(n,pat) for pat in p.strip('{} ').split()))
    inputs = {}
    for cmd in re.findall(r'set_input_delay\b.*?(?:\[all_inputs\s+-no_clocks\]|\[get_ports\s+(?:\{[^}]*\}|[^\]]+)\])',commands,re.S):
        clock = re.search(r'-clock\s+(\S+)',cmd)[1]; assert clock in domains
        if '[all_inputs' in cmd:
            selected = ports
        else:
            pats = re.search(r'\[get_ports\s+(.+)\]',cmd,re.S)[1].strip('{} ').split()
            selected = [p for p in ports if any(p == pat or fnmatchcase(p,pat) for pat in pats)]
        for p in selected:
            if p not in excluded:
                inputs.setdefault(uf.find(p),set()).add(domains[clock])
    assert inputs
    ids = g['node_ids']; idx = {n:i for i,n in enumerate(ids)}; size = len(ids); regs = set(g['register_indices'])
    loads = pin_features({**g,'endpoint_indices':list(range(size))},text,lib)[:,2].astype(float)
    wire = np.zeros(size); resistance = np.zeros(size); drive = np.ones(size); depth = np.zeros(size)
    pi_seeds = {}; reg_domains = {}; bytype = {}
    for c in cells:
        i = idx[c['name']]; bytype.setdefault(c['type'],[]).append(i)
        drive[i] = lib[c['type']]['drive']; depth[i] = float(i not in regs)
        if i in regs:
            reg_domains[i] = domains[constraints.loc[c['name'],'endpoint_clock']]
        for pin, net in c['pins'].items():
            if pin in OUTPUT_PINS or (i in regs and pin != 'D'):
                continue
            pi_seeds.setdefault(i,set()).update(inputs.get(uf.find(net),set()))
        vals = [spef[c['name']+':'+p] for p in c['pins'] if c['name']+':'+p in spef]
        if vals:
            wire[i] = max(v[0] for v in vals); resistance[i] = max(v[1] for v in vals)
    for n, i in idx.items():
        if n.startswith('port:'):
            pi_seeds.setdefault(i,set()).update(inputs.get(uf.find(n[5:]),set()))
    total = loads + wire; delay = np.zeros(size)
    for typ, indices in bytype.items():
        assert tables[typ]
        delay[indices] = np.maximum(0,np.max([lookup(t,SLEW_NS,total[indices]) for t in tables[typ]],axis=0))
    costs = np.column_stack([delay + resistance*total/1000.,total/drive,depth])
    values = propagate_launch(g,costs,pi_seeds,reg_domains,len(domains))
    result = []
    for i in g['endpoint_indices']:
        domain = domains[constraints.loc[ids[i],'endpoint_clock']]
        a = values[i,domain]; reach = np.isfinite(a[:,0]); clean = np.where(np.isfinite(a),a,0.)
        pi_delay = clean[0,0] + (budget if reach[0] else 0.)
        reg_delay = clean[1,0]
        result.append([*reach,*clean[0],*clean[1],pi_delay,max(pi_delay,reg_delay),
                       pi_delay-reg_delay if reach.all() else 0.])
    result = np.asarray(result,dtype=np.float32)
    assert result.shape == (len(g['endpoint_indices']),len(NAMES)) and np.isfinite(result).all()
    return result


def main():
    start=perf_counter(); assert torch.cuda.is_available(); torch.set_num_threads(4)
    graphs=load_graphs(); train=sorted(set(graphs)-{'jpeg'})
    protected=[p for n in ('gcd','fifo','jpeg') for base in ('xgboost_physical_full_v1','xgboost_pinload_v1')
               for p in (ROOT/'results'/base/n).iterdir() if p.is_file()]
    frozen={str(p):digest(p) for p in protected}
    sources=json.loads((ROOT/'results/xgboost_physical_full_v1/protocol.json').read_text())['physical']
    manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text())
    assert digest(LIB)==sources['liberty_sha256']
    lib=read_liberty(LIB); tables=read_tables(); tests(tables); launch_tests()
    OUT.mkdir(exist_ok=False)
    write(OUT/'protocol.json',dict(test_design='jpeg',train_designs=train,params=BASE,feature_names=NAMES,
        fixed_slew_ns=SLEW_NS,dataset_sha256=EXPECTED_SHA,sources=sources,frozen_controls=frozen,
        source_hashes={p.name:digest(p) for p in [Path(__file__),Path(__file__).with_name('jpeg_liberty_candidate.py'),
        Path(__file__).with_name('xgboost_pinload_experiment.py'),Path(__file__).with_name('xgboost_physical_features.py'),
        Path(__file__).with_name('xgboost_oof_correction.py'),ROOT/'scripts/gnn_data.py',ROOT/'scripts/extract_constraint_features.py']},
        selection='One fixed candidate. Train on 12 other designs; no JPEG labels for fitting or selection; no early stopping. Existing models frozen.',
        limitations='Exploratory previously inspected JPEG. Same-domain max paths split by launch type; fixed slew, max cell arcs/outputs, lumped RC. No STA timing features. Not exact timing analysis. Missing path quantities zero-filled with explicit reachability flags.',
        device=torch.cuda.get_device_name(0)))
    extra={}; paths={}; frames=[]; inputs={}
    known=pd.read_csv(ROOT/'results/xgboost_io_budget_audit_v1/label_free_features.csv').set_index(['design','node'])
    for n,full in graphs.items():
        g={k:full[k] for k in ('node_ids','edges','register_indices','endpoint_indices')}
        net=Path(manifest['designs'][n]['sources']['netlist']); src=sources['sources'][n]; spef=Path(src['spef'])
        assert digest(net)==src['netlist_sha256']==manifest['designs'][n]['sha256']['netlist']
        assert digest(spef)==src['spef_sha256']
        sdc=ROOT/'designs'/n/'constraint.sdc'; cf=ROOT/'data/repaired_v1'/n/'constraint_features.csv'
        constraints=pd.read_csv(cf).set_index('node'); inputs[n]={'sdc':digest(sdc),'constraints':digest(cf)}
        assert constraints.index.is_unique
        extra[n]=extract(n,g,net.read_text(),sdc.read_text(),constraints,lib,tables,read_spef(spef))
        ids=[g['node_ids'][i] for i in g['endpoint_indices']]
        ref=known.loc[[(n,i) for i in ids]]
        np.testing.assert_array_equal(extra[n][:,:2].astype(bool),ref[['input_reachable','register_reachable']].to_numpy(bool))
        f=pd.DataFrame(extra[n],columns=NAMES); f.insert(0,'node',ids); f.insert(0,'design',n); frames.append(f)
        paths[n]=path_baseline(full)
        print('PASS: launch features and independent reachability:',n,flush=True)
    write(OUT/'input_hashes.json',inputs); pd.concat(frames,ignore_index=True).to_csv(OUT/'features.csv',index=False)
    prep=fit_preprocessing({n:graphs[n] for n in train},train); assert set(prep['train_designs'])==set(train)
    arrays={n:np.column_stack([features(g,prep,paths[n]),extra[n]]) for n,g in graphs.items()}
    targets=[]
    for n in train:
        g=graphs[n]; c=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        targets.append((c-np.asarray(g['target_slack_ns'])).astype(np.float32))
    model=xgb.XGBRegressor(**BASE); model.fit(np.concatenate([arrays[n] for n in train]),np.concatenate(targets))
    assert json.loads(model.get_booster().save_config())['learner']['generic_param']['device'].startswith('cuda')
    model.save_model(OUT/'model.ubj'); joblib.dump(prep,OUT/'preprocessing.joblib')
    residual=predict(model.get_booster(),arrays['jpeg'])
    replay=xgb.Booster(); replay.load_model(OUT/'model.ubj'); replay.set_param({'device':'cuda:0'})
    np.testing.assert_allclose(residual,predict(replay,arrays['jpeg']),rtol=0,atol=1e-6)
    g=graphs['jpeg']; ids=[g['node_ids'][i] for i in g['endpoint_indices']]
    clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
    saved=pd.read_csv(ROOT/'results/xgboost_physical_full_v1/jpeg/predictions.csv').set_index('node')
    assert saved.index.is_unique and set(saved.index)==set(ids); saved=saved.loc[ids]
    np.testing.assert_allclose(saved.slack_ns,g['target_slack_ns'],rtol=0,atol=1e-9)
    saved['candidate']=clock-residual; saved.reset_index().to_csv(OUT/'predictions.csv',index=False)
    assert all(digest(p)==h for p,h in frozen.items())
    old_ok=abs(saved.baseline-saved.slack_ns)<=.1; new_ok=abs(saved.candidate-saved.slack_ns)<=.1
    summary={m:score(saved.slack_ns,saved[m]) for m in ('baseline','physical','candidate')}
    summary.update(gained=int((~old_ok & new_ok).sum()),lost=int((old_ok & ~new_ok).sum()),
        gcd_fifo_and_original_checkpoints_unchanged=True,saved_checkpoint_replay='passed',
        elapsed_seconds=perf_counter()-start,promoted=False)
    write(OUT/'summary.json',summary); print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    main()
