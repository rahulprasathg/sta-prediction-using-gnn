"""Read-only diagnosis. STA-derived columns must NEVER become model inputs."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from xgboost_pinload_experiment import ROOT,digest

def main():
    out=ROOT/'results/xgboost_path_diagnosis_v2';out.mkdir(exist_ok=False)
    manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text())
    labels=pd.read_csv(ROOT/'data/repaired_v1/endpoints.csv');summaries={};allrows=[];samples=[];traces=[]
    for design in ['jpeg','ethmac','dynamic_node']:
        rec=manifest['designs'][design];path=Path(rec['sources']['checks'])
        assert digest(path)==rec['sha256']['checks']
        checks=json.loads(path.read_text())['checks'];by_node={}
        for c in checks:
            if c.get('path_type')!='max': continue
            ep=c['endpoint']
            if c['type']=='output_delay': node='port:'+ep
            elif c['type']=='check' and ep.endswith('/D'): node=ep.rsplit('/',1)[0]
            else: continue # Reset recovery/removal is excluded from accepted data labels.
            assert node not in by_node,(design,node)
            by_node[node]=c
        saved=pd.read_csv(ROOT/'results/xgboost_pinload_v1'/design/'predictions.csv')
        df=labels[labels.design==design].merge(saved[['node','baseline']],on='node',validate='one_to_one')
        rows=[]
        for _,r in df.iterrows():
            c=by_node[r.node];p=c['source_path'];assert p
            sta_slack=c['slack']*1e9
            assert abs(sta_slack-r.slack_ns)<=1e-9,(design,r.node,sta_slack,r.slack_ns)
            first=p[0]['arrival']*1e9;cell=wire=0.;arcs=[]
            for a,b in zip(p,p[1:]):
                dt=(b['arrival']-a['arrival'])*1e9
                kind='cell' if a.get('instance') and a.get('instance')==b.get('instance') else 'wire'
                if kind=='cell': cell+=dt
                else: wire+=dt
                arcs.append(dict(kind=kind,from_pin=a['pin'],to_pin=b['pin'],cell=b.get('cell'),delay_ns=dt))
            arrival=c['data_arrival_time']*1e9
            assert abs(first+cell+wire-p[-1]['arrival']*1e9)<1e-6
            err=r.baseline-r.slack_ns
            row=dict(design=design,node=r.node,node_kind=r.node_kind,cell_type=r.cell_type,logic_depth=r.logic_depth,
                upstream_data_fanout_max=r.upstream_data_fanout_max,slack_ns=r.slack_ns,predicted_slack_ns=r.baseline,
                error_ns=err,absolute_error_ns=abs(err),miss=bool(abs(err)>.1),
                diagnostic_launch='register' if p[0].get('instance') else 'input',
                diagnostic_startpoint=c['startpoint'],diagnostic_cell_path_ns=cell,diagnostic_wire_path_ns=wire,
                diagnostic_launch_arrival_ns=first,diagnostic_data_arrival_ns=arrival,
                diagnostic_max_slew_ns=max(v.get('slew',0.) for v in p)*1e9,
                diagnostic_max_load_ff=max(v.get('capacitance',0.) for v in p)*1e15,
                diagnostic_cell_arcs=sum(a['kind']=='cell' for a in arcs),diagnostic_setup_margin_ns=c.get('margin',0.)*1e9)
            rows.append(row)
        frame=pd.DataFrame(rows);allrows.append(frame)
        for hit in [False,True]:
            chosen=frame[frame.miss==hit].sort_values('absolute_error_ns',ascending=not hit).head(10)
            samples.append(chosen)
            for node in chosen.node:
                c=by_node[node]
                traces.append(dict(design=design,node=node,diagnostic_only=True,startpoint=c['startpoint'],endpoint=c['endpoint'],source_path=c['source_path']))
        group=[]
        for (kind,launch,miss),g in frame.groupby(['node_kind','diagnostic_launch','miss']):
            group.append(dict(node_kind=kind,launch=launch,miss=bool(miss),n=len(g),
                median_abs_error_ns=float(g.absolute_error_ns.median()),median_cell_path_ns=float(g.diagnostic_cell_path_ns.median()),
                median_wire_path_ns=float(g.diagnostic_wire_path_ns.median()),median_max_slew_ns=float(g.diagnostic_max_slew_ns.median()),
                median_max_load_ff=float(g.diagnostic_max_load_ff.median())))
        summaries[design]=dict(endpoints=len(frame),misses=int(frame.miss.sum()),groups=group,
            worst=frame.sort_values('absolute_error_ns',ascending=False).head(3).to_dict('records'))
        print(design,json.dumps(summaries[design]),flush=True)
        del checks,by_node
    pd.concat(allrows).to_csv(out/'diagnostic_only_all.csv',index=False)
    pd.concat(samples).to_csv(out/'representative_cases.csv',index=False)
    (out/'diagnostic_only_paths.json').write_text(json.dumps(traces))
    (out/'summary.json').write_text(json.dumps(dict(designs=summaries,scope='Diagnostic ONLY; every diagnostic_* column derives from STA labels/reports and is forbidden as a prediction feature. No training or predictor changes.',source_sha256=digest(__file__)),indent=2))

if __name__=='__main__':main()
