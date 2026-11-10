"""Explicit all-development training and restricted label-free deployment.

No changes to the historical holdout preprocessing guard. New inference reads
only a mapped netlist, SDC, electrical profile, Liberty, SPEF and frozen model.
Unsupported SDC commands fail closed; this first deployment supports one ideal
rising-edge clock, uniform I/O delays and the existing Nangate45 profile.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/pin_timing'), str(ROOT/'scripts')]
from gnn_data import load_graphs, EXPECTED_SHA, SCHEMA_KEYS
from extract_structural_features_v3 import extract_v3
from extract_structural_features import FLOPS, CELL_FAMILIES
from prepare_gnn_dataset import data_graph
from parse_netlist import parse_cells, parse_aliases, UnionFind
from xgboost_pinload_experiment import path_baseline, read_liberty, LIB
from xgboost_oof_correction import BASE, features, predict
import deployment_physics as physics

DESIGNS = ['aes','dynamic_node','ethmac','fifo','gcd','jpeg','s298','s344','s386','s400','s510','spi','uart']

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write(p, value):
    Path(p).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')

def utc():
    return datetime.now(timezone.utc).isoformat()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def parse_sdc(text, profile):
    # Deliberately restricted grammar. Tcl substitutions and arbitrary source
    # commands are not executed. Every non-comment command must match in full.
    commands=[]
    for line in (text+'\n'+profile).replace('\\\n',' ').splitlines():
        line=line.split('#',1)[0].strip()
        if line:
            commands.append(line)
    num=r'([0-9]+(?:\.[0-9]*)?)'
    ident=r'([A-Za-z_][A-Za-z0-9_]*)'
    patterns={
        'top':rf'current_design {ident}',
        'clock':rf'create_clock -name {ident} -period {num} \[get_ports {ident}\]',
        'input':rf'set_input_delay -clock {ident} {num} \[all_inputs -no_clocks\]',
        'output':rf'set_output_delay -clock {ident} {num} \[all_outputs\]',
        'driver':rf'set_driving_cell -lib_cell BUF_X1 -from_pin A -pin Z\s+-input_transition_rise {num} -input_transition_fall {num}\s+\[all_inputs -no_clocks\]',
        'load':rf'set_load -pin_load {num} \[all_outputs\]',
        'slew':rf'set_clock_transition {num} \[get_clocks \*\]',
        'setup':rf'set_clock_uncertainty -setup {num} \[get_clocks \*\]',
        'hold':rf'set_clock_uncertainty -hold {num} \[get_clocks \*\]',
    }
    values={}
    for command in commands:
        hits=[(key,re.fullmatch(pattern,command)) for key,pattern in patterns.items()]
        hits=[(key,m) for key,m in hits if m]
        require(len(hits)==1, f'Unsupported SDC/profile command: {command}')
        key,m=hits[0]
        require(key not in values,f'Duplicate SDC command: {key}')
        values[key]=m.groups()
    require(set(values)==set(patterns),'Missing required timing/profile commands')
    clock,period,port=values['clock']
    require(clock==port,'Clock name must equal its primary input port')
    require(values['input'][0]==values['output'][0]==clock,'Multiple clock domains unsupported')
    require(float(period)>0,'Non-positive clock period')
    require(tuple(map(float,values['driver']))==(.04,.04),'Unsupported input driver slew')
    require(float(values['load'][0])==3.898636,'Unsupported output load')
    require(float(values['slew'][0])==.04,'Unsupported ideal clock slew')
    require(float(values['setup'][0])==.05,'Unsupported setup uncertainty')
    require(float(values['hold'][0])==.02,'Unsupported hold uncertainty')
    return dict(top=values['top'][0],clock=clock,clocks={clock:float(period)},
                period=float(period),input_delay=float(values['input'][1]),
                output_delay=float(values['output'][1]),supported_scope='single ideal rising clock; uniform IO; benchmark_v1 electrical profile')

def make_graph(netlist, config, schema):
    text=Path(netlist).read_text()
    cells=parse_cells(text)
    require(cells and len({c['name'] for c in cells})==len(cells),'Empty or duplicate cells')
    require(len(re.findall(r'^\s*module\s+',text,re.M))==1,'Hierarchy unsupported')
    require(re.search(r'^\s*module\s+'+re.escape(config['top'])+r'\s*\(',text,re.M),'Top mismatch')
    # Count all instantiations, not just supported library patterns.
    instances=re.findall(r'^\s*(\S+)\s+(\S+)\s*\(.*?\);',text,re.M|re.S)
    instances=[p for p in instances if p[0]!='module']
    require(len(instances)==len(cells),'Unparsed/unsupported netlist instance')
    lib=read_liberty(LIB)
    for c in cells:
        require(c['type'] in lib and c['type'].rsplit('_X',1)[0] in CELL_FAMILIES, f'Unsupported cell {c["type"]}')
        require(set(c['pins'])<=set(lib[c['type']]['pins']),'Unknown library pin')
    uf=UnionFind()
    for a,b in parse_aliases(text):
        uf.union(a,b)
    buffers={uf.find(c['pins']['Z']):uf.find(c['pins']['A']) for c in cells
             if c['type'].rsplit('_X',1)[0] in {'BUF','CLKBUF'}}
    def origin(net):
        seen=set(); net=uf.find(net)
        while net in buffers:
            require(net not in seen,'Clock-buffer cycle'); seen.add(net); net=buffers[net]
        return net
    for c in cells:
        if c['type'] in FLOPS:
            require(origin(c['pins']['CK'])==uf.find(config['clock']),'Gated/generated/nonmatching clock')
    graph,regs=data_graph(Path(netlist))
    structural={r['node']:r for r in extract_v3(Path(netlist))}
    names=sorted(graph); idx={n:i for i,n in enumerate(names)}
    excluded=[n for n in names if structural[n]['is_constant_output']]
    endpoints=sorted(regs | {n for n in names if n.startswith('port:') and n not in excluded})
    require(endpoints,'No eligible endpoints')
    cons=pd.DataFrame([dict(node=n,endpoint_clock=config['clock'],clock_period_ns=config['period'],
         configured_input_delay_ns=config['input_delay'],endpoint_output_delay_ns=config['output_delay'] if n.startswith('port:') else 0.) for n in endpoints]).set_index('node')
    g=dict(design='external',node_ids=names,**schema,
           node_categories=[[structural[n][k] for k in schema['categorical_names']] for n in names],
           node_numeric=[[float(structural[n][k]) for k in schema['numeric_names']] for n in names],
           edges=[[idx[u],idx[v]] for u,v in sorted(graph.edges())],
           register_indices=sorted(idx[n] for n in regs),endpoint_indices=[idx[n] for n in endpoints],
           endpoint_constraints=cons[schema['constraint_names']].to_numpy().tolist())
    return g,cons,dict(nodes=len(names),registers=len(regs),eligible_endpoints=len(endpoints),
                       excluded_constant_outputs=excluded,netlist_sha256=sha(netlist))

def fit_deployment_preprocessing(graphs):
    require(sorted(graphs)==DESIGNS,'Deployment fit requires exactly the 13 accepted development designs')
    require(sha(ROOT/'data/repaired_v1/endpoints.csv')==EXPECTED_SHA,'Development dataset changed')
    gs=[graphs[n] for n in DESIGNS]
    schema={k:gs[0][k] for k in SCHEMA_KEYS}
    require(all(all(g[k]==schema[k] for k in SCHEMA_KEYS) for g in gs),'Schema mismatch')
    return dict(train_designs=DESIGNS,dataset_sha256=EXPECTED_SHA,schema=schema,
        scope='deployment fit on all development data; no holdout claim',
        categories=OneHotEncoder(handle_unknown='ignore',sparse_output=False).fit(np.concatenate([np.array(g['node_categories'],dtype=object) for g in gs])),
        numeric=StandardScaler().fit(np.concatenate([np.array(g['node_numeric'],dtype=float) for g in gs])),
        constraints=StandardScaler().fit(np.concatenate([np.array(g['endpoint_constraints'],dtype=float) for g in gs])))

def train(output):
    require(not output.exists(),'Use a fresh model output directory')
    graphs=load_graphs(); prep=fit_deployment_preprocessing(graphs)
    cache_path=ROOT/'results/xgboost_pin_timing_v1/label_free_features.csv'
    require(sha(cache_path)=='29d2f7c830b493fea64131e13dc1e2dc5e8301f6297aef342bdd555bd4be10ff','Physical feature cache changed')
    cache=pd.read_csv(cache_path); xs=[]; ys=[]
    for n in DESIGNS:
        g=graphs[n]; ids=[g['node_ids'][i] for i in g['endpoint_indices']]
        physical=cache[cache.design==n].set_index('node').loc[ids,physics.NAMES].to_numpy(dtype=np.float32)
        xs.append(np.column_stack([features(g,prep,path_baseline(g)),physical]))
        clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
        ys.append((clock-np.asarray(g['target_slack_ns'])-physical[:,6]).astype(np.float32))
    x=np.concatenate(xs); y=np.concatenate(ys)
    require(x.shape[0]==len(y)==19686 and np.isfinite(x).all() and np.isfinite(y).all(),'Invalid training matrix')
    output.mkdir(parents=True)
    write(output/'training_protocol.json',dict(created_utc=utc(),designs=DESIGNS,rows=len(y),columns=x.shape[1],
        params=BASE,dataset_sha256=EXPECTED_SHA,cache_sha256=sha(cache_path),
        policy='One fixed 300-tree model trained once on all 13 development designs; equal endpoint weights; no early stopping, sweep, routing or new-circuit labels'))
    model=xgb.XGBRegressor(**BASE); model.fit(x,y)
    device=json.loads(model.get_booster().save_config())['learner']['generic_param']['device']
    require(device.startswith('cuda'),'CUDA not used')
    model.save_model(output/'model.ubj'); joblib.dump(prep,output/'preprocessing.joblib')
    check=xgb.Booster(); check.load_model(output/'model.ubj')
    np.testing.assert_allclose(predict(model.get_booster(),x),predict(check,x),rtol=0,atol=1e-6)
    write(output/'training_audit.json',dict(completed_utc=utc(),device=device,checkpoint_replay='passed',
         model_sha256=sha(output/'model.ubj'),preprocessing_sha256=sha(output/'preprocessing.joblib'),
         xgboost=xgb.__version__,numpy=np.__version__,training_rows=len(y),features=x.shape[1]))
    print('PASS: one deployment GPU fit and saved-checkpoint replay',flush=True)

def infer(netlist,sdc,profile,spef,model_dir,output):
    require(not output.exists(),'Use a fresh prediction directory')
    audit=json.loads((model_dir/'training_audit.json').read_text())
    require(sha(model_dir/'model.ubj')==audit['model_sha256'],'Model changed')
    require(sha(model_dir/'preprocessing.joblib')==audit['preprocessing_sha256'],'Preprocessing changed')
    prep=joblib.load(model_dir/'preprocessing.joblib')
    config=parse_sdc(sdc.read_text(),profile.read_text())
    g,cons,coverage=make_graph(netlist,config,prep['schema'])
    physical,stats=physics.extract('external',g,netlist.read_text(),sdc.read_text(),cons,spef,
                                 physics.read_pin_tables(),read_liberty(LIB),config)
    matrix=np.column_stack([features(g,prep,path_baseline(g)),physical])
    model=xgb.Booster();model.load_model(model_dir/'model.ubj');model.set_param({'device':'cpu'})
    correction=predict(model,matrix)
    prediction=config['period']-physical[:,6].astype(float)-correction
    require(np.isfinite(prediction).all(),'Non-finite prediction')
    output.mkdir(parents=True)
    ids=[g['node_ids'][i] for i in g['endpoint_indices']]
    pd.DataFrame(dict(node=ids,predicted_slack_ns=prediction)).to_csv(output/'predictions.csv',index=False)
    table=pd.DataFrame(physical,columns=physics.NAMES); table.insert(0,'node',ids)
    table.to_csv(output/'physical_features.csv',index=False)
    write(output/'input_graph.json',g)
    write(output/'inference_audit.json',dict(created_utc=utc(),coverage=coverage,physical=stats,config=config,
          inputs={str(p):sha(p) for p in [netlist,sdc,profile,spef,LIB,model_dir/'model.ubj',model_dir/'preprocessing.joblib']},
          predictions_sha256=sha(output/'predictions.csv'),labels_read=False))
    print(json.dumps(coverage),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest='command',required=True)
    p=sub.add_parser('train');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('infer')
    for name in ['netlist','sdc','profile','spef','model-dir','output']:
        p.add_argument('--'+name,type=Path,required=True)
    args=vars(ap.parse_args()); command=args.pop('command')
    (train if command=='train' else infer)(**args)
