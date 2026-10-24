import argparse, hashlib, json, re, subprocess
from pathlib import Path
from collections import Counter
R=Path('/home/rahul/fyp')
O=R/'results/electrical_repair/automated_v1'
DESIGNS=['fifo','spi','s298','s344','s386','s400','s510','jpeg','ethmac']
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def endpoints(p):
 return Counter(c['endpoint'] for c in json.loads(p.read_text())['checks'] if c['type']=='output_delay' or (c['type']=='check' and c['endpoint'].endswith('/D')))
def stage(o,n,cmd,marker):
 log=o/(n+'.log'); done=o/(n+'.done')
 if done.exists(): return
 print(o.name,n,'running',flush=True)
 with log.open('w') as f: q=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT,timeout=7200)
 s=log.read_text()
 if q.returncode or re.search(r'(?im)^\s*(Error\b|\[ERROR|PREPARATION_FAILED:)',s) or marker not in s: raise RuntimeError(str(log))
 done.write_text('completed\n')
def repair(d):
 o=O/d; o.mkdir(parents=True,exist_ok=True); src=R/'designs'/d
 top,=re.findall(r'^current_design\s+(\w+)\s*$',(src/'constraint.sdc').read_text(),re.M)
 inputs=[src/'netlist.v',src/'constraint.sdc',R/'constraints/benchmark_v1/profile.tcl',Path('/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib'),R/'technology/nangate45/setRC.tcl',Path(__file__),R/'scripts/repair_uart_profile.tcl']
 hashes={str(p):digest(p) for p in inputs}; mf=o/'inputs.json'
 if mf.exists(): assert json.loads(mf.read_text())==hashes,'Inputs changed: use a new output version'
 else: mf.write_text(json.dumps(hashes,indent=2))
 s=(R/'scripts/repair_uart_profile.tcl').read_text().replace('set root [file dirname [file dirname [file normalize [info script]]]]',f'set root {{{R}}}').replace('results/electrical_repair/benchmark_v1/uart',f'results/electrical_repair/automated_v1/{d}').replace('designs/uart',f'designs/{d}').replace('link_design uart',f'link_design {top}')
 (o/'repair.tcl').write_text(s)
 stage(o,'repair',['openroad','-no_init','-exit',str(o/'repair.tcl')],'REPAIR_CANDIDATE_SAVED:')
 s=(R/'results/electrical_repair/benchmark_v1/uart/validate_sta.tcl').read_text().replace('benchmark_v1/uart',f'automated_v1/{d}').replace('link_design uart',f'link_design {top}')
 s=s.replace('report_check_types -max_capacitance -max_slew -violators -digits 6',f'report_check_types -max_capacitance -max_slew -violators -digits 6 > {o}/independent_electrical.rpt')
 s=s.replace('exit',f'report_checks -path_delay max -digits 6 > {o}/independent_setup.rpt\nputs VALIDATION_REPORTS_SAVED\nexit')
 (o/'validate_sta.tcl').write_text(s)
 stage(o,'sta',['/home/rahul/OpenSTA/build/sta','-no_init','-exit',str(o/'validate_sta.tcl')],'VALIDATION_REPORTS_SAVED')
 s=(R/'results/electrical_repair/gcd/equivalence.ys').read_text().replace('designs/gcd',f'designs/{d}').replace('results/electrical_repair/gcd/post_repair.v',f'results/electrical_repair/automated_v1/{d}/post_repair.v').replace('prep -top gcd',f'prep -top {top}').replace('rename gcd',f'rename {top}').replace('equiv_simple\n','equiv_simple -short\nequiv_simple\n')
 (o/'equivalence.ys').write_text(s)
 stage(o,'equivalence',['yosys','-Q','-T','-s',str(o/'equivalence.ys')],'Equivalence successfully proven!')
 a,b=endpoints(src/'endpoint_checks.json'),endpoints(o/'endpoint_checks.json')
 assert a==b and all(v==1 for v in b.values()),'Endpoint mismatch'
 for p in inputs: assert digest(p)==hashes[str(p)],'Input changed during run'
 count=(o/'independent_electrical.rpt').read_text().count('(VIOLATED)')
 slacks=re.findall(r'([-+\d.]+)\s+slack',(o/'independent_setup.rpt').read_text()); assert slacks
 result=dict(design=d,status='electrical_candidate_validated' if count==0 else 'electrical_violations_remaining',equivalence=True,endpoints=len(b),endpoint_identity_preserved=True,electrical_violations=count,worst_reported_max_slack_ns=min(map(float,slacks)),scope='typical ideal-clock placement-RC experiment; not signoff; datasets unchanged')
 (o/'validation.json').write_text(json.dumps(result,indent=2)+'\n'); return result
if __name__=='__main__':
 ap=argparse.ArgumentParser(); ap.add_argument('--designs',nargs='+',choices=DESIGNS,default=DESIGNS); args=ap.parse_args()
 O.mkdir(parents=True,exist_ok=True); sf=O/'summary.json'; summary=json.loads(sf.read_text()) if sf.exists() else {}
 for d in args.designs:
  try: summary[d]=repair(d)
  except Exception as e: summary[d]=dict(design=d,status='failed',error=str(e))
  sf.write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary[d]),flush=True)
 print('BATCH_FINISHED',flush=True)
