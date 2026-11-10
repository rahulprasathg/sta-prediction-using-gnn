"""Post-evaluation audit only: independently rescore and check Yosys connectivity.

Does not change the frozen method, model, physical inputs or predictions.
"""
import csv
import hashlib
import json
import math
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'results/independent_validation_v1'
LIB=Path('/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    summary=json.loads((OUT/'summary.json').read_text())
    seal=json.loads((OUT/'prediction_seal.json').read_text())
    for p,h in seal['hashes'].items():assert sha(p)==h,p
    audits={};all_errors=[]
    for name in ['fresh_divider16','fresh_cordic8']:
        folder=OUT/name
        checks=json.loads((folder/'reference_checks.json').read_text())['checks']
        reference={}
        for c in checks:
            if c['path_type']!='max':continue
            if c['type']=='output_delay':node='port:'+c['endpoint']
            elif c['type']=='check' and c['endpoint'].endswith('/D'):node=c['endpoint'][:-2]
            else:continue
            assert node not in reference
            reference[node]=float(c['slack'])*1e9
        with (folder/'prediction/predictions.csv').open() as f:
            predictions={r['node']:float(r['predicted_slack_ns']) for r in csv.DictReader(f)}
        assert set(reference)==set(predictions)
        errors=[predictions[n]-reference[n] for n in sorted(reference)]
        hits=sum(abs(e)<=.1 for e in errors); all_errors.extend(errors)
        assert hits==summary['per_design'][name]['correct']
        assert math.isclose(sum(abs(e) for e in errors)/len(errors),summary['per_design'][name]['mae_ns'],abs_tol=1e-12)
        # Independent parser: use Yosys bit identities and library pin directions.
        script=f'read_liberty -lib {LIB}\nread_verilog {folder}/post_repair.v\nhierarchy -check -top {name}\ncheck -assert\nwrite_json {folder}/connectivity_yosys.json\n'
        (folder/'connectivity_check.ys').write_text(script)
        with (folder/'connectivity_check.log').open('w') as f:
            subprocess.run(['yosys','-Q','-T','-s',str(folder/'connectivity_check.ys')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
        module=json.loads((folder/'connectivity_yosys.json').read_text())['modules'][name]
        graph=json.loads((folder/'prediction/input_graph.json').read_text())
        cells=module['cells']; drivers={};registers=set()
        for node,c in cells.items():
            if c['type'].split('_X')[0] in {'DFF','DFFR','DFFS'}:registers.add(node)
            for pin,bits in c['connections'].items():
                if c['port_directions'][pin]=='output':
                    for bit in bits:
                        assert bit not in drivers or drivers[bit]==node
                        drivers[bit]=node
        edges=set();outputs=set()
        for node,c in cells.items():
            for pin,bits in c['connections'].items():
                if c['port_directions'][pin]!='input' or (node in registers and pin!='D'):continue
                for bit in bits:
                    if bit in drivers:edges.add((drivers[bit],node))
        for port,p in module['ports'].items():
            if p['direction']!='output':continue
            for i,bit in enumerate(p['bits']):
                suffix=f'[{i+p.get("offset",0)}]' if len(p['bits'])>1 else ''
                node='port:'+port+suffix;outputs.add(node)
                if bit in drivers:edges.add((drivers[bit],node))
        ids=graph['node_ids']
        assert set(ids)==set(cells)|outputs
        assert edges=={(ids[i],ids[j]) for i,j in graph['edges']}
        assert registers=={ids[i] for i in graph['register_indices']}
        assert registers|outputs=={ids[i] for i in graph['endpoint_indices']}
        audits[name]=dict(endpoints=len(reference),correct=hits,yosys_cells=len(cells),
             independent_yosys_data_edges=len(edges),connectivity='exact',
             min_reference_slack_ns=min(reference.values()),max_reference_slack_ns=max(reference.values()))
    assert sum(abs(e)<=.1 for e in all_errors)==summary['pooled']['correct']
    assert len(all_errors)==summary['pooled']['endpoints']
    result=dict(status='passed',per_design=audits,pooled_correct=sum(abs(e)<=.1 for e in all_errors),
       pooled_endpoints=len(all_errors),rmse_ns=math.sqrt(sum(e*e for e in all_errors)/len(all_errors)),
       prediction_seal_sha256=sha(OUT/'prediction_seal.json'),
       scope='Independent standard-library rescore from raw OpenSTA JSON; independent Yosys connectivity; no refitting or prediction changes')
    (OUT/'independent_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
