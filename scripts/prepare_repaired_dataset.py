"""Build a separate endpoint table from the accepted repaired manifest."""
from pathlib import Path
import csv, hashlib, json, math, re
from time import perf_counter
from extract_structural_features_v3 import extract_v3
from extract_constraint_features import extract_constraints, configuration
from prepare_ml_dataset import DESIGNS, STRUCTURAL, CONSTRAINTS, NUMERIC
R=Path(__file__).resolve().parents[1]
OUT=R/'data/repaired_v1'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write_csv(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def keyed(rows):
    result={x['node']:x for x in rows}
    assert len(result)==len(rows),'Duplicate feature row'
    return result

def audit_sdc(design):
    p=R/'designs'/design/'constraint.sdc'
    text=p.read_text()
    clocks,_,input_delay,output_delay=configuration(design)
    actual=dict((name,float(period)) for name,period in re.findall(r'create_clock -name (\S+) -period ([0-9.]+)',text))
    assert actual==clocks,(design,'clock configuration drift')
    commands=re.findall(r'^set_(input|output)_delay[^\n]*',text,re.M)
    found=re.findall(r'^set_(input|output)_delay\s+(?:-max\s+([0-9.]+)|-clock\s+\S+\s+\[expr ([0-9.* ]+)\])',text,re.M)
    assert len(found)==len(commands) and found,(design,'unsupported I/O delay syntax')
    for kind,value,expression in found:
        parsed=float(value) if value else math.prod(float(x) for x in expression.split('*'))
        assert math.isclose(parsed,input_delay if kind=='input' else output_delay,abs_tol=1e-12)
    return {'sdc':str(p),'sdc_sha256':sha(p),'clocks':clocks}

def main():
    manifest_path=OUT/'manifest.json';manifest=json.loads(manifest_path.read_text())
    assert manifest['status']=='validated_graphs' and set(manifest['designs'])==set(DESIGNS)
    combined=[];records={}
    for design,expected in DESIGNS.items():
        start=perf_counter();record=manifest['designs'][design]
        for key,path in record['sources'].items():
            assert sha(Path(path))==record['sha256'][key],(design,key,'source drift')
        sdc=audit_sdc(design)
        netlist=Path(record['sources']['netlist']);folder=OUT/design
        structural_rows=extract_v3(netlist)
        constraint_rows=extract_constraints(R/'designs'/design,netlist=netlist)
        structural=keyed(structural_rows);constraints=keyed(constraint_rows)
        graph=json.loads((folder/'labeled_graph.json').read_text())
        assert graph['graph']['slack_unit']=='ns' and graph['graph']['analysis']=='max'
        nodes=graph['nodes'];ids={n['id'] for n in nodes}
        assert len(ids)==len(nodes) and ids==set(structural)
        assert set(constraints)=={n for n,row in structural.items() if row['node_kind'] in {'register','output'}}
        rows=[]
        for node in nodes:
            if node.get('is_endpoint') is not True: continue
            key=node['id'];features=structural[key];metadata=constraints[key]
            assert features['cell_type']==node['cell_type'] and features['node_kind']==node['endpoint_kind']
            assert features['is_constant_output']==0
            row={'design':design,'node':key}
            row.update({k:features[k] for k in STRUCTURAL});row.update({k:metadata[k] for k in CONSTRAINTS})
            for k in NUMERIC: assert math.isfinite(float(row[k])) and float(row[k])>=0,(design,key,k)
            assert row['clock_period_ns']>0
            row['slack_ns']=float(node['slack_ns']);assert math.isfinite(row['slack_ns'])
            rows.append(row)
        assert len(rows)==expected,(design,len(rows),expected)
        write_csv(folder/'structural_features_v3.csv',structural_rows)
        write_csv(folder/'constraint_features.csv',constraint_rows)
        combined.extend(rows)
        slacks=[x['slack_ns'] for x in rows]
        records[design]={**sdc,'netlist_sha256':sha(netlist),'graph_sha256':sha(folder/'labeled_graph.json'),'structural_sha256':sha(folder/'structural_features_v3.csv'),'constraints_sha256':sha(folder/'constraint_features.csv'),'endpoints':len(rows),'slack_min_ns':min(slacks),'slack_max_ns':max(slacks),'violations':sum(x<0 for x in slacks),'feature_seconds':perf_counter()-start}
        print(design, len(rows),'labels; slack',min(slacks),'to',max(slacks),'ns; violations',records[design]['violations'],flush=True)
    assert len(combined)==19686 and len({(x['design'],x['node']) for x in combined})==len(combined)
    dataset=OUT/'endpoints.csv';write_csv(dataset,combined)
    report={'status':'validated_feature_table','dataset_sha256':sha(dataset),'manifest_sha256':sha(manifest_path),'designs':records,'rows':len(combined),'columns':list(combined[0]),'scope':'Repaired typical-corner ideal-clock placement-RC benchmark; constraints/profile metadata are assumptions, slack is target only.','profile':str(R/'constraints/benchmark_v1/profile.tcl'),'profile_sha256':sha(R/'constraints/benchmark_v1/profile.tcl')}
    (OUT/'feature_validation.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('PASS:',len(combined),'repaired endpoint rows saved to',dataset,flush=True)
if __name__=='__main__': main()
