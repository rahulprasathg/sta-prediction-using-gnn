"""Label-free grounded-RC-tree Elmore delays, in ns; no STA input."""
from collections import defaultdict
import re
import numpy as np


def tree_delays(root, edges, caps, sinks):
    adjacency=defaultdict(dict)
    for a,b,r in edges:
        assert r>0
        if a==b:continue  # SPEF self resistor carries no current.
        if b in adjacency[a]:
            r=1/(1/r+1/adjacency[a][b])
        adjacency[a][b]=r;adjacency[b][a]=r
    parent={root:None};order=[root];branch={}
    for a in order:
        for b,r in adjacency[a].items():
            if b==parent[a]:continue
            assert b not in parent, 'RC network is not a tree'
            parent[b]=a;branch[b]=r;order.append(b)
    assert set(adjacency)<=set(parent) and set(caps)<=set(parent) and set(sinks)<=set(parent), 'Disconnected RC nodes'
    downstream={a:float(caps.get(a,0.)) for a in order}
    for b in reversed(order[1:]):downstream[parent[b]]+=downstream[b]
    arrival={root:0.}
    for b in order[1:]:arrival[b]=arrival[parent[b]]+branch[b]*downstream[b]/1000.
    return {s:arrival[s] for s in sinks}


def read_elmore(path,lib,output_load=3.898636):
    text=path.read_text()
    assert re.search(r'\*C_UNIT\s+1\s+FF\b',text) and re.search(r'\*R_UNIT\s+1\s+KOHM\b',text)
    assert 'PIN_CAP NONE' in text and '*NAME_MAP' not in text
    driver_max={};sink_delays={};net_count=0
    for block in text.split('*D_NET ')[1:]:
        lines=block.splitlines();net,wirecap=lines[0].split();wirecap=float(wirecap)
        roots=[];sinks=[];caps=defaultdict(float);edges=[];section=None;wiretotal=0.
        for line in lines[1:]:
            p=line.split()
            if not p:continue
            if p[0] in ('*CONN','*CAP','*RES','*END'):section=p[0];continue
            if section=='*CONN':
                assert p[0] in ('*I','*P')
                node,direction=p[1:3]
                is_driver=(p[0]=='*I' and direction=='O') or (p[0]=='*P' and direction=='I')
                if is_driver:roots.append(node)
                else:
                    assert direction in ('I','O');sinks.append(node)
                    if p[0]=='*I':
                        typ=p[p.index('*D')+1];pin=node.rsplit(':',1)[-1]
                        caps[node]+=lib[typ]['pins'][pin]['cap']
                    else:caps[node]+=output_load
            elif section=='*CAP':
                assert len(p)==3, 'Coupling capacitance unsupported'
                cap=float(p[2]);assert cap>=0;caps[p[1]]+=cap;wiretotal+=cap
            elif section=='*RES':
                assert len(p)==4;edges.append((p[1],p[2],float(p[3])))
        assert abs(wiretotal-wirecap)<=max(.001,wirecap*1e-4),net
        assert len(roots)==1,(net,roots)
        values=tree_delays(roots[0],edges,caps,sinks)
        assert roots[0] not in driver_max
        driver_max[roots[0]]=max(values.values(),default=0.)
        sink_delays.update({(roots[0],sink):delay for sink,delay in values.items()})
        net_count+=1
    return driver_max,sink_delays,dict(nets=net_count,driver_count=len(driver_max),sink_count=len(sink_delays))


def tests():
    # Independent branches: the far branch's resistance must not delay the near load.
    d=tree_delays('r',[('r','a',1.),('r','b',10.)],{'a':1.,'b':2.},['a','b'])
    np.testing.assert_allclose([d['a'],d['b']],[.001,.02])
    d=tree_delays('r',[('r','a',1.),('a','b',2.),('r','r',.000001)],{'a':1.,'b':2.},['a','b'])
    np.testing.assert_allclose([d['a'],d['b']],[.003,.007])
    try:tree_delays('r',[('r','a',1.),('a','b',1.),('b','r',1.)],{'b':1.},['b'])
    except AssertionError:pass
    else:raise AssertionError('Cycle not detected')
    print('PASS: Elmore units, series/branch loads, self-resistor handling, cycle rejection',flush=True)
