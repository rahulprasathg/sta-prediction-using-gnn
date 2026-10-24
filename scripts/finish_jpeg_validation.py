"""Run JPEG formal proof with resource evidence and validate only on success."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parents[1]
P=R/'results/electrical_repair/automated_v1/jpeg'
O=P/'constant_fixed'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def endpoints(p):
 return Counter(c['endpoint'] for c in json.loads(p.read_text())['checks'] if c['type']=='output_delay' or(c['type']=='check' and c['endpoint'].endswith('/D')))
def main():
 script=P/'equivalence_checkpointed.ys'
 log=P/'equivalence_checkpointed.log'
 checkpoint=P/'before_induction.il'
 source=(P/'equivalence_constant_fixed.ys').read_text()
 assert 'equiv_induct -seq 4' in source
 source=source.replace('equiv_induct -seq 4',f'write_rtlil {checkpoint}\nequiv_induct -seq 4')
 script.write_text(source)
 files=[P/'post_repair_constant_fixed.v',P/'post_repair.spef',R/'designs/jpeg/netlist.v',O/'endpoint_checks.json']
 hashes={str(p):sha(p) for p in files}
 (O/'proof_inputs.json').write_text(json.dumps(hashes,indent=2)+'\n')
 print('JPEG proof started; logs and memory usage are being saved.',flush=True)
 with log.open('w') as f:
  run=subprocess.run(['/usr/bin/time','-v','-o',str(P/'proof_resources.txt'),'yosys','-Q','-T','-s',str(script)],stdout=f,stderr=subprocess.STDOUT,cwd=R)
 (P/'equivalence_checkpointed.exitcode').write_text(str(run.returncode)+'\n')
 text=log.read_text()
 assert run.returncode==0 and 'Equivalence successfully proven!' in text, f'Proof not accepted: exit={run.returncode}; inspect {log} and proof_resources.txt'
 assert not re.search(r'Warning: Wire .*has no driver',text),'Undriven wire requires inspection'
 for p in files: assert sha(p)==hashes[str(p)],'Input changed during proof'
 a,b=endpoints(R/'designs/jpeg/endpoint_checks.json'),endpoints(O/'endpoint_checks.json')
 assert a==b and len(b)==4403 and all(n==1 for n in b.values()),'Endpoint mismatch'
 assert not (O/'independent_electrical.rpt').read_text().strip(),'Electrical report requires inspection'
 sta=(O/'sta.log').read_text()
 assert not re.search(r'(?im)^\s*Error\b',sta) and 'unconstrained endpoint' not in sta,'STA diagnostics require inspection'
 out=R/'data/repaired_v1/jpeg';out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(R/'scripts/build_dataset.py'),str(P/'post_repair_constant_fixed.v'),str(O/'endpoint_checks.json'),str(out/'labeled_graph.json')],cwd=R,check=True)
 graph=json.loads((out/'labeled_graph.json').read_text())
 assert Counter(n['endpoint'] for n in graph['nodes'] if n.get('is_endpoint'))==b
 proof_count=re.findall(r'Of those cells (\d+) are proven and 0 are unproven',text)
 result=dict(design='jpeg',status='candidate_validated',proof_points=int(proof_count[-1]),endpoints=4403,electrical_violations=0,sha256=hashes,proof_scope='explicit clock/reset model, induction from corresponding states; negative hold-time assumption for asynchronous reset release at clock edge',scope='typical ideal-clock placement-RC experiment, not signoff')
 (O/'validation.json').write_text(json.dumps(result,indent=2)+'\n');(out/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':
 try:main()
 except Exception as e:
  (O/'checkpointed_completion_error.txt').write_text(str(e)+'\n')
  print('JPEG NOT ACCEPTED:',e,flush=True)
  raise
