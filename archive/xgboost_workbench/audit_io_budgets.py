"""Derive clock-compatible launch reachability solely from netlist/SDC inputs."""
import json,re
from collections import deque
from fnmatch import fnmatchcase
from pathlib import Path
import numpy as np
import pandas as pd
from xgboost_pinload_experiment import ROOT,parse_cells,parse_aliases,UnionFind,digest,load_graphs
from extract_constraint_features import configuration
from parse_netlist import OUTPUT_PINS

def reachability(design,g,netlist,sdc,constraints):
    text=netlist.read_text();cells={c['name']:c for c in parse_cells(text)};uf=UnionFind()
    for a,b in parse_aliases(text):uf.union(a,b)
    clocks,_,budget,_=configuration(design);domains={c:i for i,c in enumerate(clocks)}
    ports=[]
    for hi,lo,name in re.findall(r'^\s*input\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;',text,re.M):
        ports.extend([f'{name}[{j}]' for j in range(min(int(hi),int(lo)),max(int(hi),int(lo))+1)] if hi else [name])
    commands=re.sub(r'#[^\n]*','',sdc.read_text()).replace('\\\n',' ')
    excluded=set(clocks)
    for p in re.findall(r'set_false_path\s+-from\s+\[get_ports\s+([^\]]+)\]',commands):
        excluded.update(n for n in ports if any(fnmatchcase(n,pat) for pat in p.strip('{} ').split()))
    input_domains={}
    matches=re.findall(r'set_input_delay\b.*?(?:\[all_inputs\s+-no_clocks\]|\[get_ports\s+(?:\{[^}]*\}|[^\]]+)\])',commands,re.S)
    for cmd in matches:
        clock=re.search(r'-clock\s+(\S+)',cmd)[1];assert clock in domains
        if '[all_inputs' in cmd:selected=ports
        else:
            pats=re.search(r'\[get_ports\s+(.+)\]',cmd,re.S)[1].strip('{} ').split()
            selected=[p for p in ports if any(p==pat or fnmatchcase(p,pat) for pat in pats)]
        for p in selected:
            if p not in excluded:input_domains[uf.find(p)]=input_domains.get(uf.find(p),0)|(1<<domains[clock])
    assert input_domains,design
    ids={n:i for i,n in enumerate(g['node_ids'])};regs=set(g['register_indices']);size=len(ids)
    capture_pi=[0]*size;launch_pi=[0]*size;launch_reg=[0]*size
    for n,c in cells.items():
        i=ids[n]
        for pin,net in c['pins'].items():
            if pin in OUTPUT_PINS or (i in regs and pin!='D'):continue
            capture_pi[i]|=input_domains.get(uf.find(net),0)
        if i in regs:launch_reg[i]=1<<domains[constraints.loc[n,'endpoint_clock']]
        else:launch_pi[i]=capture_pi[i]
    parents=[[] for _ in range(size)];succ=[[] for _ in range(size)];degree=[0]*size
    for s,t in g['edges']:
        parents[t].append(s)
        if t not in regs:succ[s].append(t);degree[t]+=1
    queue=deque(i for i in range(size) if degree[i]==0);seen=0
    while queue:
        s=queue.popleft();seen+=1
        for t in succ[s]:
            launch_pi[t]|=launch_pi[s];launch_reg[t]|=launch_reg[s];degree[t]-=1
            if degree[t]==0:queue.append(t)
    assert seen==size
    rows=[]
    for i in g['endpoint_indices']:
        n=g['node_ids'][i];mask=1<<domains[constraints.loc[n,'endpoint_clock']]
        pi=capture_pi[i] if i in regs else launch_pi[i];reg=0 if i in regs else launch_reg[i]
        if i in regs:
            for s in parents[i]:pi|=launch_pi[s];reg|=launch_reg[s]
        pi=bool(pi&mask);reg=bool(reg&mask)
        rows.append(dict(design=design,node=n,input_reachable=pi,register_reachable=reg,
            input_only=pi and not reg,register_only=reg and not pi,mixed=pi and reg,
            known_input_offset_ns=budget if pi and not reg else 0.,
            known_output_offset_ns=float(constraints.loc[n,'endpoint_output_delay_ns'])))
    return pd.DataFrame(rows)

def main():
    out=ROOT/'results/xgboost_io_budget_audit_v1';out.mkdir(exist_ok=False)
    graphs=load_graphs();manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text());frames=[]
    for n,g in graphs.items():
        r=manifest['designs'][n];net=Path(r['sources']['netlist']);assert digest(net)==r['sha256']['netlist']
        constraints=pd.read_csv(ROOT/'data/repaired_v1'/n/'constraint_features.csv').set_index('node')
        f=reachability(n,g,net,ROOT/'designs'/n/'constraint.sdc',constraints);frames.append(f)
        print(n, f[['input_only','register_only','mixed']].sum().to_dict(),flush=True)
    features=pd.concat(frames,ignore_index=True);assert len(features)==19686
    features.to_csv(out/'label_free_features.csv',index=False)
    diagnostic=pd.read_csv(ROOT/'results/xgboost_path_diagnosis_v2/diagnostic_only_all.csv')
    merged=diagnostic.merge(features,on=['design','node'],validate='one_to_one')
    groups=merged.groupby(['design','input_only','register_only','mixed','diagnostic_launch']).agg(n=('node','size'),misses=('miss','sum'),median_error_ns=('error_ns','median')).reset_index()
    groups.to_csv(out/'diagnostic_groups.csv',index=False)
    print(groups.to_string(index=False),flush=True)
    (out/'protocol.json').write_text(json.dumps(dict(source_sha256=digest(__file__),scope='Feature extraction independent of labels/STA reports. Separate diagnostic join only. No training. Budget from accepted configuration; input clock associations/false paths from SDC; registers terminate upstream reachability.',feature_rows=len(features)),indent=2))

if __name__=='__main__':main()
