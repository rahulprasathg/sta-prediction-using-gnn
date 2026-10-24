"""Reconcile accepted JPEG/ETHMAC graphs without rerunning accepted proofs."""
from pathlib import Path
from collections import Counter
import json, hashlib, math
import networkx as nx
R=Path(__file__).resolve().parents[1]
O=R/'data/repaired_v1'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 m=json.loads((O/'manifest.json').read_text())
 reviewed_path=R/'results/electrical_repair/automated_v1/reviewed_status.json'
 reviewed=json.loads(reviewed_path.read_text())
 for d,expected in [('ethmac',10629),('jpeg',4403)]:
  base=R/'results/electrical_repair/automated_v1'/d
  validation=base/'constant_fixed/validation.json'
  if not validation.exists(): continue
  v=json.loads(validation.read_text()); assert v['status']=='candidate_validated'
  for name,digest in v.get('sha256',v.get('files',{})).items(): assert sha(Path(name))==digest,name
  proof=base/('equivalence_checkpointed.log' if d=='jpeg' else 'equivalence_constant_fixed.log')
  assert 'Equivalence successfully proven!' in proof.read_text()
  assert int(proof.with_suffix('.exitcode').read_text())==0
  target=O/d/'labeled_graph.json'; data=json.loads(target.read_text())
  nodes=data['nodes']; edges=data.get('edges',data.get('links',[]))
  ids={n['id'] for n in nodes}; assert len(ids)==len(nodes)
  labeled=[n for n in nodes if n.get('is_endpoint')]
  checks=base/'constant_fixed/endpoint_checks.json'
  expected_ids=Counter(c['endpoint'] for c in json.loads(checks.read_text())['checks'] if c['type']=='output_delay' or(c['type']=='check' and c['endpoint'].endswith('/D')))
  assert Counter(n['endpoint'] for n in labeled)==expected_ids
  assert len(labeled)==expected and all(c==1 for c in expected_ids.values())
  assert all(math.isfinite(n['slack_ns']) for n in labeled)
  assert all(e['source'] in ids and e['target'] in ids for e in edges)
  g=nx.DiGraph();g.add_nodes_from(ids);g.add_edges_from((e['source'],e['target']) for e in edges)
  for n in nodes:
   if n.get('cell_type','').startswith('DFF'): g.remove_edges_from(list(g.out_edges(n['id'])))
  assert nx.is_directed_acyclic_graph(g)
  sources={'netlist':str(base/'post_repair_constant_fixed.v'),'checks':str(checks),'proof':str(proof),'profile':str(R/'constraints/benchmark_v1/profile.tcl')}
  record={'nodes':len(nodes),'edges':len(edges),'labeled_endpoints':len(labeled),'sources':sources,'sha256':{k:sha(Path(p)) for k,p in sources.items()},'proof_scope':v['proof_scope'],'scope':v['scope']}
  data['graph']['repair_provenance']=record
  target.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
  m['designs'][d]=record;m['withheld'].pop(d,None);reviewed[d]=v
  print(d, 'PASS:',len(labeled),'labels, finite slack, valid edges, combinational acyclicity')
 m['status']='validated_graphs' if len(m['designs'])==13 and not m['withheld'] else 'partial_validated_graphs'
 m['total_labeled_endpoints']=sum(r['labeled_endpoints'] for r in m['designs'].values())
 if m['status']=='validated_graphs': assert m['total_labeled_endpoints']==19686
 (O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 reviewed_path.write_text(json.dumps(reviewed,indent=2)+'\n')
 print(m['status'],len(m['designs']),'designs',m['total_labeled_endpoints'],'labels')
if __name__=='__main__': main()
