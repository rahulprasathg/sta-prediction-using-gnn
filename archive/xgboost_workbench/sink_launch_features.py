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


def propagate_launch(g, costs, pi_seeds, reg_domains, domain_count, edge_wire=None, pi_wire=None):
    edge_wire = edge_wire or {}
    pi_wire = pi_wire or {}
    """Return arrivals at endpoints; registers launch independently of input cones."""
    size = len(g['node_ids']); regs = set(g['register_indices'])
    incoming = np.full((size, domain_count, 2, costs.shape[1]), -np.inf)
    for i, domains in pi_seeds.items():
        for d in domains:
            incoming[i, d, 0] = 0.
            incoming[i, d, 0, 0] = pi_wire.get(i, 0.)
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
            arrival = outputs[s].copy()
            arrival[..., 0] += edge_wire.get((s, t), 0.)
            incoming[t] = np.maximum(incoming[t], arrival)
            degree[t] -= 1
            if degree[t] == 0:
                queue.append(t)
    assert seen == size, 'Combinational cycle'
    for t in regs:
        for s in parents[t]:
            arrival = outputs[s].copy()
            arrival[..., 0] += edge_wire.get((s, t), 0.)
            incoming[t] = np.maximum(incoming[t], arrival)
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


def extract(design, g, text, sdc, constraints, lib, tables, spef, sink_delays):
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
    edge_wire = {}; pi_wire = {}; graph_edges = {tuple(e) for e in g['edges']}
    for (source, target), value in sink_delays.items():
        target_name = target.rsplit(':',1)[0] if ':' in target else 'port:'+target
        if target_name not in idx: continue
        t = idx[target_name]
        if ':' in source:
            source_name = source.rsplit(':',1)[0]
            if source_name in idx and (idx[source_name],t) in graph_edges:
                key=(idx[source_name],t); edge_wire[key]=max(edge_wire.get(key,0.),value)
        elif uf.find(source) in inputs:
            pi_wire[t]=max(pi_wire.get(t,0.),value)
    missing=graph_edges-set(edge_wire)
    assert not missing, ('Unmapped data edges', design, list(missing)[:5])
    costs = np.column_stack([delay,total/drive,depth])
    values = propagate_launch(g,costs,pi_seeds,reg_domains,len(domains),edge_wire,pi_wire)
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


