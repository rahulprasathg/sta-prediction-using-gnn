"""Build versioned graph JSONs from explicitly validated repair checkpoints."""
from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,sys
import networkx as nx
R=Path(__file__).resolve().parents[1]
OUT=R/'data/repaired_v1'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def endpoints(p):
 return Counter(c['endpoint'] for c in json.loads(p.read_text())['checks'] if c['type']=='output_delay' or(c['type']=='check' and c['endpoint'].endswith('/D')))
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 manifest={'status':'partial_validated_graphs','withheld':{'jpeg':'corrected proof has no final success','ethmac':'initial proof unresolved'},'profile':'benchmark_v1','designs':{}}
 for d in ['gcd','uart','dynamic_node','aes','fifo','spi','s298','s344','s386','s400','s510']:
  if d=='gcd':
   base=R/'results/electrical_repair/gcd'; checks=R/'results/constraint_profile/gcd/benchmark_v1/endpoint_checks.json'; proof=base/'equivalence.log'
  elif d in ['uart','dynamic_node','aes']:
   base=R/'results/electrical_repair/benchmark_v1'/d
   if d=='aes':base=base/'setup_repair'
   checks=base/'endpoint_checks.json';proof=base/'equivalence.log'
  else:
   base=R/'results/electrical_repair/automated_v1'/d;checks=base/'endpoint_checks.json'
   proof=base/('equivalence_induction.log' if d=='fifo' else 'equivalence.log' if d=='spi' else 'equivalence_global_clock.log')
  netlist=base/'post_repair.v'
  assert 'Equivalence successfully proven!' in proof.read_text(),d
  a,b=endpoints(R/'designs'/d/'endpoint_checks.json'),endpoints(checks)
  assert a==b and all(v==1 for v in b.values()),d
  out=OUT/d;out.mkdir(exist_ok=True)
  target=out/'labeled_graph.json'
  subprocess.run([sys.executable,str(R/'scripts/build_dataset.py'),str(netlist),str(checks),str(target)],check=True,cwd=R,capture_output=True,text=True)
  data=json.loads(target.read_text()); nodes=data['nodes']
  labeled=[n for n in nodes if n.get('is_endpoint')]
  assert Counter(n['endpoint'] for n in labeled)==b,d
  node_ids={n['id'] for n in nodes}
  edges=data.get('edges',data.get('links',[]))
  assert all(e['source'] in node_ids and e['target'] in node_ids for e in edges),d
  H=nx.DiGraph();H.add_nodes_from(node_ids);H.add_edges_from((e['source'],e['target']) for e in edges)
  for n in nodes:
   if n.get('cell_type','').startswith('DFF'):H.remove_edges_from(list(H.out_edges(n['id'])))
  assert nx.is_directed_acyclic_graph(H),d
  sources={'netlist':str(netlist),'checks':str(checks),'proof':str(proof),'profile':str(R/'constraints/benchmark_v1/profile.tcl')}
  record={'nodes':len(nodes),'edges':len(edges),'labeled_endpoints':len(labeled),'sources':sources,'sha256':{k:sha(Path(v)) for k,v in sources.items()},'proof_scope':'corresponding state with explicit clock/reset assumptions where used; not physical signoff'}
  data['graph']['repair_provenance']=record
  target.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
  manifest['designs'][d]=record
  (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
  print(f'{d}: {len(nodes)} nodes, {len(edges)} edges, {len(labeled)} labels; PASS',flush=True)
 print('Total labels:',sum(x['labeled_endpoints'] for x in manifest['designs'].values()),flush=True)
if __name__=='__main__':main()
