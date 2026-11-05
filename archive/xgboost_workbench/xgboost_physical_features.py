"""Label-free SPEF features. Requires the accepted placed/repaired circuit."""
import json
import re
from pathlib import Path
import numpy as np
from xgboost_pinload_experiment import ROOT, LIB, digest, read_liberty, parse_cells, parse_aliases, UnionFind, propagate, pin_features

NAMES=['driver_total_load_ff','driver_wire_cap_ff','driver_wire_resistance_kohm',
       'path_total_load_per_drive_sum','path_log_total_load_per_drive_sum',
       'path_wire_rc_sum_ns','cone_wire_cap_max_ff','cone_wire_rc_max_ns']

def read_spef(path):
    text=path.read_text()
    for unit,expected in [('C','FF'),('R','KOHM')]:
        assert re.search(r'\*'+unit+r'_UNIT\s+1\s+'+expected+r'\b',text),path
    assert 'PIN_CAP NONE' in text, 'Unexpected inclusion of pin capacitance'
    assert '*NAME_MAP' not in text, 'Mapped-name SPEF requires explicit decoding'
    result={}
    for block in text.split('*D_NET ')[1:]:
        lines=block.splitlines(); name,cap=lines[0].split(); cap=float(cap)
        assert cap>=0
        section=None; drivers=[]; resistance=0.; caps=0.
        for line in lines[1:]:
            p=line.split()
            if not p: continue
            if p[0] in ('*CONN','*CAP','*RES','*END'):
                section=p[0]; continue
            if section=='*CONN' and p[0]=='*I' and p[2]=='O': drivers.append(p[1])
            if section=='*RES': resistance+=float(p[-1])
            if section=='*CAP': caps+=float(p[-1])
        assert abs(caps-cap)<=max(.001,cap*1e-4),(name,caps,cap)
        assert resistance>=0
        for driver in drivers:
            assert driver not in result,driver
            result[driver]=(cap,resistance)
    assert result, path
    return result

def features(graph,text,lib,spef):
    cells={c['name']:c for c in parse_cells(text)}
    size=len(graph['node_ids']); wc=np.zeros(size); wr=np.zeros(size); strength=np.ones(size)
    # Existing scalar pin-load extractor uses aliases and counts each sink pin.
    allgraph={**graph,'endpoint_indices':list(range(size))}
    pinload=pin_features(allgraph,text,lib)[:,2].astype(float)
    missing=[]
    for i,name in enumerate(graph['node_ids']):
        if name not in cells: continue
        c=cells[name]; strength[i]=lib[c['type']]['drive']
        vals=[]
        for pin in c['pins']:
            if lib[c['type']]['pins'][pin]['direction']=='output':
                key=name+':'+pin
                if key in spef: vals.append(spef[key])
                else: missing.append(key)
        if vals: wc[i]=max(v[0] for v in vals);wr[i]=max(v[1] for v in vals)
    # Missing unconnected outputs may legitimately have zero load; reject connected ones.
    uf=UnionFind()
    for a,b in parse_aliases(text): uf.union(a,b)
    loaded={uf.find(net) for c in cells.values() for pin,net in c['pins'].items()
            if lib[c['type']]['pins'][pin]['direction']=='input'}
    loaded.update(uf.find(n[5:]) for n in graph['node_ids'] if n.startswith('port:'))
    bad=[]
    for p in missing:
        name,pin=p.rsplit(':',1)
        if uf.find(cells[name]['pins'][pin]) in loaded: bad.append(p)
    assert not bad, ('Connected drivers absent from SPEF',bad[:10])
    total=pinload+wc; rc=wr*total/1000. # kOhm * fF -> ps -> ns; proxy, not Elmore delay
    driver=np.zeros((size,3))
    for s,t in graph['edges']: driver[t]=np.maximum(driver[t],[total[s],wc[s],wr[s]])
    sums=propagate(graph,np.column_stack([total/strength,np.log1p(total/strength),rc]))
    maxima=propagate(graph,np.column_stack([wc,rc]),maximum=True)
    out=np.column_stack([driver,sums,maxima])[graph['endpoint_indices']].astype(np.float32)
    assert out.shape==(len(graph['endpoint_indices']),len(NAMES)) and np.isfinite(out).all()
    return out

def prepare(graphs):
    manifest=json.loads((ROOT/'data/repaired_v1/manifest.json').read_text());lib=read_liberty(LIB)
    output={};sources={}
    for name,g in graphs.items():
        record=manifest['designs'][name];net=Path(record['sources']['netlist'])
        assert digest(net)==record['sha256']['netlist']
        spef=net.with_suffix('.spef')
        if not spef.is_file():
            validation=Path(record['sources']['checks']).parent/'validate_sta.tcl'
            script=validation.read_text()
            assert re.search(r'^read_verilog\s+'+re.escape(str(net))+r'\s*$',script,re.M)
            matches=re.findall(r'^read_spef\s+(\S+)\s*$',script,re.M)
            assert len(matches)==1,validation
            spef=Path(matches[0])
        output[name]=features(g,net.read_text(),lib,read_spef(spef))
        sources[name]={'spef':str(spef),'spef_sha256':digest(spef),'netlist_sha256':digest(net)}
        print('Physical inputs checked:',name,flush=True)
    return output,dict(sources=sources,liberty_sha256=digest(LIB),extractor_sha256=digest(Path(__file__)),feature_names=NAMES,
        limitation='Requires repaired placement SPEF. Net RC sum is a proxy, not exact path delay. No STA reports or timing labels used as features.')
