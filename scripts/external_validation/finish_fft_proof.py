"""Resume FFT proof with verified constants and bounded, separate processes."""
from pathlib import Path
import hashlib, json, resource, subprocess, time, sys

DESIGN = sys.argv[1] if len(sys.argv) > 1 else 'fft64'
assert DESIGN in ('fft64', 'rv32im')
P = Path('/home/rahul/fyp/results/external_validation_v1') / DESIGN
A = P / 'proof_constants_v2'
LIB = '/home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
audit = json.loads((P / 'constant_restoration_all_v2_audit.json').read_text())
assert sha(P / 'post_repair_constants_all_v2.v') == audit['candidate_sha256']
assert sha(P / 'flow_input.v') == audit['reference_sha256']
running = subprocess.check_output(['ps', '-eo', 'comm='], text=True).split()
assert not set(running) & {'yosys','openroad','abc','yosys-abc'}, 'EDA job running'
A.mkdir(exist_ok=True)

def limit():
    cap = 6 * 1024**3
    resource.setrlimit(resource.RLIMIT_AS, (cap, cap))

def stage(name, script, timeout=600):
    status = A / (name + '.json')
    if status.exists():
        saved = json.loads(status.read_text())
        assert saved['returncode'] == 0, f'Previous failed stage: {name}'
        print('Reusing ' + name, flush=True)
        return
    log = A / (name + '.log')
    assert not log.exists(), 'Unrecorded attempt exists: ' + name
    ys = A / (name + '.ys')
    ys.write_text(script)
    print('Starting ' + name, flush=True)
    start = time.monotonic()
    with log.open('w') as out:
        try:
            r = subprocess.run(['yosys','-Q','-T','-s',str(ys)], stdout=out,
                stderr=subprocess.STDOUT, timeout=timeout, preexec_fn=limit)
            code = r.returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    result = dict(returncode=code, seconds=round(time.monotonic()-start,1),
                  log_sha256=sha(log), script_sha256=sha(ys))
    status.write_text(json.dumps(result, indent=2)+'\n')
    print(name + ': ' + json.dumps(result), flush=True)
    lines = log.read_text(errors='replace').splitlines()
    for line in lines:
        if any(s in line for s in ('Warning:', 'ERROR:', 'Of those', 'Proved ', 'Equivalence successfully')):
            print(line, flush=True)
    assert code == 0, f'{name} failed; see {log}'

for label, filename in [('gold','flow_input.v'),('gate','post_repair_constants_all_v2.v')]:
    stage('prepare_gold' if label == 'gold' else 'prepare_gate_all_v2',
        f'read_liberty -ignore_miss_func {LIB}\nread_verilog {P / filename}\n'
        f'hierarchy -check -top {DESIGN}\nrename -hide {DESIGN}/c:*\n'
        f'prep -top {DESIGN} -flatten\nrename {DESIGN} {label}\n'
        f'select -clear\nselect {label}\nwrite_rtlil -selected {A / (label+".il")}\n')

stage('structure', f'read_rtlil {A / "gold.il"}\nread_rtlil {A / "gate.il"}\n'
    'equiv_make gold gate equiv\nhierarchy -top equiv\n'
    'equiv_struct -fwd -icells -maxiter 2\n'
    f'write_rtlil {A / "structure.il"}\nequiv_status\n')
stage('simplify_v3', f'read_rtlil {A / "structure.il"}\nhierarchy -top equiv\n'
    'opt_expr\nopt_merge\nopt_clean\nequiv_struct -fwd -icells -maxiter 20\nopt_clean\n'
    f'write_rtlil {A / "simplify_v3.il"}\nequiv_status\n', 300)
stage('short_sat_v3', f'read_rtlil {A / "simplify_v3.il"}\nhierarchy -top equiv\n'
    f'equiv_simple -short\nwrite_rtlil {A / "short_sat_v3.il"}\nequiv_status\n', 300)
stage('final_sat_v3', f'read_rtlil {A / "short_sat_v3.il"}\nhierarchy -top equiv\n'
    f'equiv_simple\nwrite_rtlil {A / "final.il"}\nequiv_status -assert\n', 300)
assert 'Equivalence successfully proven!' in (A / 'final_sat_v3.log').read_text()
record = dict(passed=True, candidate=str(P/'post_repair_constants_all_v2.v'),
    candidate_sha256=sha(P/'post_repair_constants_all_v2.v'),
    reference_sha256=sha(P/'flow_input.v'),
    method='Hide cell instance names before flattening; separate preparation processes; forward structural and SAT proof',
    hashes={str(f):sha(f) for f in sorted(A.iterdir()) if f.is_file()})
(P / 'equivalence_constants_v2_audit.json').write_text(json.dumps(record,indent=2)+'\n')
print(DESIGN.upper() + ' CORRECTED NETLIST EQUIVALENCE PASSED', flush=True)
