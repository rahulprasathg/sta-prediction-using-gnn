"""Diagnostic-only decomposition of path proxies against accepted STA paths.

Every output involving STA is forbidden as a model input. No model fitting.
"""
import json
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from jpeg_liberty_candidate import read_tables,lookup,SLEW_NS
from xgboost_pinload_experiment import ROOT,LIB,digest,read_liberty,parse_cells,pin_features,load_graphs
from xgboost_physical_features import read_spef

OUT=ROOT/'results/path_proxy_audit_v1'


def main():
    start=perf_counter();assert not OUT.exists()
    graphs=load_graphs();manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text())
    provenance=json.loads((ROOT/'results/xgboost_physical_full_v1/protocol.json').read_text())['physical']
    lib=read_liberty(LIB);tables=read_tables();assert digest(LIB)==provenance['liberty_sha256']
    feature_file=ROOT/'results/xgboost_jpeg_launch_v1/features.csv'
    launch=pd.read_csv(feature_file).set_index(['design','node'])
    selected_path=ROOT/'results/xgboost_protected_designs_v4/predictions.csv'
    protected={str(p):digest(p) for p in (ROOT/'results/xgboost_protected_designs_v4').iterdir() if p.is_file()}
    selected=pd.read_csv(selected_path).set_index(['design','node'])
    rows=[];source_hashes={};examples=[]
    for design,g in graphs.items():
        rec=manifest['designs'][design];net=Path(rec['sources']['netlist']);checks_path=Path(rec['sources']['checks'])
        assert digest(net)==rec['sha256']['netlist'] and digest(checks_path)==rec['sha256']['checks']
        spef_path=Path(provenance['sources'][design]['spef']);assert digest(spef_path)==provenance['sources'][design]['spef_sha256']
        source_hashes[design]=dict(netlist=digest(net),checks=digest(checks_path),spef=digest(spef_path))
        spef=read_spef(spef_path);cells=parse_cells(net.read_text());ids={n:i for i,n in enumerate(g['node_ids'])};size=len(ids)
        loads=pin_features({**g,'endpoint_indices':list(range(size))},net.read_text(),lib)[:,2].astype(float)
        wire=np.zeros(size);res=np.zeros(size);delay=np.zeros(size);bytype={}
        for c in cells:
            i=ids[c['name']];bytype.setdefault(c['type'],[]).append(i)
            vals=[spef[c['name']+':'+p] for p in c['pins'] if c['name']+':'+p in spef]
            if vals:wire[i]=max(v[0] for v in vals);res[i]=max(v[1] for v in vals)
        total=loads+wire
        for typ,ix in bytype.items():
            delay[ix]=np.maximum(0,np.max([lookup(t,SLEW_NS,total[ix]) for t in tables[typ]],axis=0))
        rc=res*total/1000.
        accepted={}
        for c in json.loads(checks_path.read_text())['checks']:
            if c.get('path_type')!='max':continue
            if c['type']=='output_delay':n='port:'+c['endpoint']
            elif c['type']=='check' and c['endpoint'].endswith('/D'):n=c['endpoint'].rsplit('/',1)[0]
            else:continue
            assert n not in accepted;accepted[n]=c
        for ei in g['endpoint_indices']:
            n=g['node_ids'][ei];check=accepted[n];p=check['source_path'];truth=selected.loc[(design,n)]
            assert abs(check['slack']*1e9-truth.slack_ns)<1e-9
            actual_cell=0.;actual_wire=0.;arcrows=[]
            for a,b in zip(p,p[1:]):
                delta=(b['arrival']-a['arrival'])*1e9
                cell=bool(a.get('instance')) and a.get('instance')==b.get('instance')
                if cell:actual_cell+=delta
                else:actual_wire+=delta
                arcrows.append(dict(kind='cell' if cell else 'wire',source=a['pin'],target=b['pin'],actual_delay_ns=delta))
            is_reg=bool(p[0].get('instance'))
            if is_reg:actual_cell+=p[0]['arrival']*1e9
            source_outputs=[]
            for point in p:
                inst=point.get('instance')
                if not inst:continue
                pin=point['pin'].rsplit('/',1)[-1]
                if lib[point['cell']]['pins'][pin]['direction']=='output':source_outputs.append(inst)
            assert len(source_outputs)==len(set(source_outputs))
            ix=[ids[v] for v in source_outputs]
            proxy_cell=float(delay[ix].sum());proxy_wire=float(rc[ix].sum())
            feature=launch.loc[(design,n)];full_proxy=float(feature.reg_delay_ns if is_reg else feature.pi_delay_ns)
            actual_path=actual_cell+actual_wire
            expected_actual=p[-1]['arrival']*1e9-(0. if is_reg else p[0]['arrival']*1e9)
            assert abs(actual_path-expected_actual)<1e-6
            row=dict(design=design,node=n,launch='register' if is_reg else 'input',output=n.startswith('port:'),
                miss=bool(abs(truth.selected_slack_ns-truth.slack_ns)>.1),prediction_error_ns=truth.selected_slack_ns-truth.slack_ns,
                actual_cell_ns=actual_cell,actual_wire_ns=actual_wire,actual_path_ns=actual_path,
                same_path_proxy_cell_ns=proxy_cell,same_path_proxy_wire_ns=proxy_wire,
                cell_proxy_error_ns=proxy_cell-actual_cell,wire_proxy_error_ns=proxy_wire-actual_wire,
                full_graph_proxy_ns=full_proxy,full_proxy_error_ns=full_proxy-actual_path,
                alternative_path_excess_ns=full_proxy-proxy_cell-proxy_wire,
                startpoint=check['startpoint'],path_outputs=len(ix))
            rows.append(row)
            if design=='jpeg' and len(examples)<8:
                examples.append(dict(node=n,diagnostic_only=True,arcs=arcrows,
                    source_costs=[dict(node=v,cell_delay_proxy_ns=float(delay[ids[v]]),wire_delay_proxy_ns=float(rc[ids[v]]),
                                       pin_load_ff=float(loads[ids[v]]),wire_cap_ff=float(wire[ids[v]]),resistance_kohm=float(res[ids[v]])) for v in source_outputs]))
        print('Audited:',design,len(g['endpoint_indices']),flush=True)
    df=pd.DataFrame(rows);assert len(df)==19686 and not df.duplicated(['design','node']).any()
    grouped=df.groupby(['design','launch']).agg(endpoints=('node','size'),misses=('miss','sum'),
        median_actual_path_ns=('actual_path_ns','median'),median_actual_wire_ns=('actual_wire_ns','median'),
        median_cell_proxy_error_ns=('cell_proxy_error_ns','median'),median_wire_proxy_error_ns=('wire_proxy_error_ns','median'),
        median_alternative_path_excess_ns=('alternative_path_excess_ns','median'),median_full_proxy_error_ns=('full_proxy_error_ns','median')).reset_index()
    summary={}
    for label,part in [('jpeg',df[df.design=='jpeg']),('other_12',df[df.design!='jpeg'])]:
        summary[label]=dict(endpoints=len(part),misses=int(part.miss.sum()),
            median_cell_error_ns=float(part.cell_proxy_error_ns.median()),median_wire_error_ns=float(part.wire_proxy_error_ns.median()),
            median_path_selection_excess_ns=float(part.alternative_path_excess_ns.median()),
            median_full_error_ns=float(part.full_proxy_error_ns.median()),
            wire_overestimate_gt_100ps=int((part.wire_proxy_error_ns>.1).sum()),
            cell_overestimate_gt_100ps=int((part.cell_proxy_error_ns>.1).sum()),
            path_selection_excess_gt_100ps=int((part.alternative_path_excess_ns>.1).sum()))
    assert all(digest(p)==h for p,h in protected.items())
    OUT.mkdir();df.to_csv(OUT/'DIAGNOSTIC_ONLY_endpoints.csv',index=False)
    grouped.to_csv(OUT/'DIAGNOSTIC_ONLY_groups.csv',index=False)
    (OUT/'DIAGNOSTIC_ONLY_sample_arcs.json').write_text(json.dumps(examples,indent=2))
    summary.update(scope='Diagnostic ONLY: uses accepted STA paths/arrivals. Never use these files as model inputs. No model fitting or prediction changes.',
        sources=source_hashes,source_sha256=digest(__file__),selected_predictions_sha256=digest(selected_path),
        launch_features_sha256=digest(feature_file),elapsed_seconds=perf_counter()-start)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2));(OUT/'source.py').write_bytes(Path(__file__).read_bytes())
    print(grouped.to_string(index=False));print(json.dumps({k:summary[k] for k in ['jpeg','other_12']},indent=2))


if __name__=='__main__':main()
