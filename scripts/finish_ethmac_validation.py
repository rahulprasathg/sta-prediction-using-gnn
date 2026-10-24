import json, re, subprocess, sys, time, hashlib
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[1]
P=R/'results/electrical_repair/automated_v1/ethmac'
O=P/'constant_fixed'
def running():
    listing=subprocess.run(['ps','-eo','comm,args'],capture_output=True,text=True).stdout
    return any(line.split(None,1)[0]=='yosys' and 'ethmac/equivalence_constant_fixed.ys' in line for line in listing.splitlines() if line.split())
def endpoints(path):
    return Counter(c['endpoint'] for c in json.loads(path.read_text())['checks'] if c['type']=='output_delay' or(c['type']=='check' and c['endpoint'].endswith('/D')))
def main():
    start=time.monotonic(); last=0
    while running():
        if time.monotonic()-start>7200: raise RuntimeError('Watcher timed out; proof was not terminated')
        if time.monotonic()-last>=60:
            with (P/'equivalence_constant_fixed.log').open('rb') as f:
                f.seek(max(0,(P/'equivalence_constant_fixed.log').stat().st_size-350));tail=f.read().decode(errors='replace')
            print('Proof running:',tail.splitlines()[-1] if tail.splitlines() else '',flush=True);last=time.monotonic()
        time.sleep(5)
    time.sleep(2)
    log=(P/'equivalence_constant_fixed.log').read_text()
    assert 'Equivalence successfully proven!' in log, 'Proof stopped without success; candidate remains pending'
    code=P/'equivalence_constant_fixed.exitcode'
    if code.exists(): assert code.read_text().strip()=='0','Nonzero proof exit code'
    a,b=endpoints(R/'designs/ethmac/endpoint_checks.json'),endpoints(O/'endpoint_checks.json')
    assert a==b and len(b)==10629 and all(n==1 for n in b.values()),'Endpoint mismatch'
    assert not (O/'independent_electrical.rpt').read_text().strip(),'Electrical report requires inspection'
    sta=(O/'sta.log').read_text()
    assert not re.search(r'(?im)^\s*Error\b',sta),'STA error'
    assert 'unconstrained endpoint' not in sta,'Unconstrained endpoint warning'
    for f,original in [('original_netlist.v','netlist.v'),('constraint.sdc','constraint.sdc')]:
        assert (P/f).read_bytes()==(R/'designs/ethmac'/original).read_bytes(),'Original changed'
    out=R/'data/repaired_v1/ethmac';out.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,str(R/'scripts/build_dataset.py'),str(P/'post_repair_constant_fixed.v'),str(O/'endpoint_checks.json'),str(out/'labeled_graph.json')],cwd=R,check=True)
    graph=json.loads((out/'labeled_graph.json').read_text())
    assert Counter(n['endpoint'] for n in graph['nodes'] if n.get('is_endpoint'))==b
    proof_count=re.findall(r'Of those cells (\d+) are proven and 0 are unproven',log)
    result={'design':'ethmac','status':'candidate_validated','endpoints':len(b),'proof_points':int(proof_count[-1]) if proof_count else None,'electrical_violations':0,'proof_scope':'clk2fflogic and induction from corresponding states; documented asynchronous reset-edge assumption','scope':'typical, ideal clocks, placement RC; reset timing excluded; minimum I/O budgets not supplied; not signoff','files':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [P/'post_repair_constant_fixed.v',O/'endpoint_checks.json',P/'post_repair.spef',P/'equivalence_constant_fixed.ys']}}
    (O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':
    try: main()
    except Exception as e:
        O.mkdir(parents=True,exist_ok=True)
        (O/'completion_error.txt').write_text(str(e)+'\n')
        print('VALIDATION_NOT_ACCEPTED:',e,flush=True)
        raise
