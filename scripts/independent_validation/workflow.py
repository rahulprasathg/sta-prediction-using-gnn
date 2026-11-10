"""Locked two-circuit evaluation: freeze -> prepare -> predict -> seal -> score."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import deployment as d

ROOT=d.ROOT
SOURCES=ROOT/'validation/independent_v1'
OUT=ROOT/'results/independent_validation_v1'
MODEL=OUT/'deployment'
PROFILE=ROOT/'constraints/benchmark_v1/profile.tcl'
NAMES=['fresh_divider16','fresh_cordic8']
STA=Path('/home/rahul/OpenSTA/build/sta')

def check_hashes(hashes):
    for p,value in hashes.items():
        d.require(d.sha(p)==value,f'Frozen input changed: {p}')

def method_check():
    lock=json.loads((OUT/'method_lock.json').read_text())
    check_hashes(lock['hashes'])
    return lock

def unscored():
    d.require(not (OUT/'labels_opened.json').exists(),'Labels have been exposed: this evaluation cannot be refrozen or retuned')

def stage(folder,name,args,marker=None):
    log=folder/(name+'.log')
    d.require(not log.exists(),f'Stage already attempted: {log}')
    t=perf_counter()
    with log.open('w') as handle:
        proc=subprocess.run(args,cwd=ROOT,stdout=handle,stderr=subprocess.STDOUT,timeout=1800)
    # Logs stay out of predictor inputs. Print only error lines, never timing
    # summaries emitted internally by the electrical repair tool.
    text=log.read_text()
    errors=[s for s in text.splitlines() if re.search(r'^\s*(Error\b|ERROR:|\[ERROR|PREPARATION_FAILED:)',s)]
    d.require(proc.returncode==0 and not errors and (marker is None or marker in text),
              f'{name} failed: {errors[:3]}; see {log}')
    return dict(seconds=perf_counter()-t,log_sha256=d.sha(log))

def freeze():
    unscored(); d.require(not (OUT/'method_lock.json').exists(),'Method already frozen')
    d.require(json.loads((OUT/'functional/summary.json').read_text())['status']=='passed','Functional tests missing')
    files=list((ROOT/'scripts/independent_validation').glob('*.py'))
    files+=list((ROOT/'scripts/pin_timing').glob('*.py'))
    files += [ROOT/'scripts'/n for n in ['gnn_data.py','parse_netlist.py','build_graph.py','build_endpoint_graph.py',
              'extract_structural_features.py','extract_structural_features_v3.py','prepare_gnn_dataset.py','extract_constraint_features.py']]
    files+=list(SOURCES.rglob('*.v'))+list(SOURCES.rglob('*.sdc'))+[SOURCES/'selection.json']
    files+=list(MODEL.iterdir())+[PROFILE,d.LIB,ROOT/'technology/nangate45/setRC.tcl']
    files+=list((ROOT/'technology/nangate45/lef').glob('*.lef'))
    files+=[ROOT/'data/repaired_v1/endpoints.csv',ROOT/'data/gnn_repaired_v1/manifest.json',
            ROOT/'results/xgboost_pin_timing_v1/label_free_features.csv']
    preserved=[]
    for name in ['xgboost_pinload_v1','xgboost_protected_designs_v7','xgboost_protected_designs_v8']:
        preserved += [p for p in (ROOT/'results'/name).rglob('*') if p.is_file()]
    preserved += [ROOT/'docs/DAILY_LOG.md',ROOT/'docs/PROGRESS.md',ROOT/'scripts/gnn_data.py']
    preserved += [p for p in (ROOT/'results/gnn_validated_v2').rglob('*') if p.is_file()]
    preserved += [p for p in (ROOT/'docs').glob('GNN_VALIDATION_V2*.md')]
    preserved += [ROOT/'scripts'/n for n in ['train_gnn_validated.py','finish_gnn_validation.py','summarize_gnn_validated.py']]
    d.write(OUT/'preserved_hashes.json',{str(p):d.sha(p) for p in preserved if p.exists()})
    files += [OUT/'preserved_hashes.json']
    record=dict(created_utc=d.utc(),source_base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
      metric='abs(predicted_slack_ns - OpenSTA_max_slack_ns) <= 0.1; percentage, MAE, RMSE, max error; per-design and pooled',
      endpoint_policy='All reachable register D pins and nonconstant output ports. Max delay only. Async reset/set and min-delay checks excluded. Enumerate every expected endpoint from netlist before STA and audit exact equality.',
      model_policy='One 300-tree depth-4 XGBoost model trained once on all 13 original designs, no selection using new labels',
      preparation='Yosys mapping; 30% utilization floorplan; placement; buffer_ports and repair_design electrical repair; placement SPEF. Repair internally uses timing/slew analysis; logs quarantined from predictor/model selection. No setup repair, no clock relaxation, no timing report exported before prediction sealing.',
      scope='Two original authored arithmetic circuits; limited initial same-library ideal-clock placement-RC evaluation. Not representative external benchmark or signoff. No speedup claim.',
      hashes={str(p):d.sha(p) for p in sorted(set(files))},
      versions={k:subprocess.check_output(cmd,text=True).strip() for k,cmd in
          [('yosys',['yosys','-V']),('openroad',['openroad','-version']),('opensta',[str(STA),'-version'])]})
    d.write(OUT/'method_lock.json',record)
    print('METHOD_FROZEN',d.sha(OUT/'method_lock.json'),flush=True)

def prepare():
    unscored();method_check()
    for name in NAMES:
        folder=OUT/name;folder.mkdir(exist_ok=False)
        source=SOURCES/name
        synth=f'read_verilog {source}/rtl.v\nsynth -flatten -top {name}\ndfflibmap -liberty {d.LIB}\nabc -liberty {d.LIB}\nclean\nwrite_verilog -noattr {folder}/mapped.v\nwrite_json {folder}/mapped.json\nstat\n'
        (folder/'synth.ys').write_text(synth)
        record={'synthesis':stage(folder,'synth',['yosys','-Q','-T','-s',str(folder/'synth.ys')])}
        tcl=f'''if {{[catch {{
cd {{{ROOT}}}
set_thread_count 4
read_lef technology/nangate45/lef/NangateOpenCellLibrary.tech.lef
read_lef technology/nangate45/lef/NangateOpenCellLibrary.macro.lef
read_liberty {d.LIB}
read_verilog {folder}/mapped.v
link_design {name}
read_sdc {source}/constraint.sdc
source {PROFILE}
initialize_floorplan -utilization 30 -aspect_ratio 1.0 -core_space 2 -site FreePDK45_38x28_10R_NP_162NW_34O
make_tracks
source technology/nangate45/setRC.tcl
place_pins -hor_layers metal3 -ver_layers metal2
global_placement -density 0.40
detailed_placement
check_placement -verbose
estimate_parasitics -placement
buffer_ports -inputs -buffer_cell BUF_X1
repair_design -verbose
detailed_placement
check_placement -verbose
estimate_parasitics -placement -spef_file {folder}/post_repair.spef
write_verilog {folder}/post_repair.v
puts PHYSICAL_INPUTS_SAVED
}} message]}} {{puts stderr "PREPARATION_FAILED: $message"; exit 1}}
'''
        (folder/'prepare.tcl').write_text(tcl)
        record['physical_preparation']=stage(folder,'prepare',['openroad','-no_init','-exit',str(folder/'prepare.tcl')],'PHYSICAL_INPUTS_SAVED')
        # Prove repaired mapped netlist preserves the pre-repair mapped circuit.
        proof=[]
        for p,label in [(folder/'mapped.v','gold'),(folder/'post_repair.v','gate')]:
            proof += [f'read_liberty -ignore_miss_func {d.LIB}',f'read_verilog {p}',f'prep -top {name} -flatten',f'rename {name} {label}',f'design -stash {label}']
        proof += ['design -copy-from gold -as gold gold','design -copy-from gate -as gate gate',
                  'equiv_make gold gate equiv','hierarchy -top equiv','equiv_simple -short','equiv_simple','equiv_status -assert']
        (folder/'equivalence.ys').write_text('\n'.join(proof)+'\n')
        record['equivalence']=stage(folder,'equivalence',['yosys','-Q','-T','-s',str(folder/'equivalence.ys')],'Equivalence successfully proven!')
        d.write(folder/'preparation_audit.json',record)
        print(name,'physical preparation and equivalence passed; no reference labels exported',flush=True)

def predictions():
    unscored(); method_check()
    for name in NAMES:
        folder=OUT/name
        d.require((folder/'preparation_audit.json').exists(),'Preparation incomplete')
        d.infer(folder/'post_repair.v',SOURCES/name/'constraint.sdc',PROFILE,folder/'post_repair.spef',MODEL,folder/'prediction')
    method_check()
    files=[OUT/'method_lock.json']
    for name in NAMES:
        folder=OUT/name
        files += list((folder/'prediction').iterdir())
        files += [folder/'post_repair.v',folder/'post_repair.spef',folder/'preparation_audit.json']
    d.write(OUT/'prediction_seal.json',dict(created_utc=d.utc(),reference_labels_generated=False,
          hashes={str(p):d.sha(p) for p in files}))
    print('ALL_PREDICTIONS_SEALED',d.sha(OUT/'prediction_seal.json'),flush=True)

def metrics(table):
    error=table.predicted_slack_ns-table.slack_ns
    actual=table.slack_ns<0; pred=table.predicted_slack_ns<0
    hits=int((abs(error)<=.1).sum())
    result=dict(correct=hits,endpoints=len(table),within_100ps_pct=100*hits/len(table),
                mae_ns=float(abs(error).mean()),rmse_ns=float(np.sqrt(np.mean(error**2))),
                max_abs_error_ns=float(abs(error).max()),actual_violations=int(actual.sum()))
    if actual.any():
        tp=int((actual&pred).sum());fp=int((~actual&pred).sum());fn=int((actual&~pred).sum())
        result['violations']=dict(tp=tp,fp=fp,fn=fn,tn=int((~actual&~pred).sum()),recall=tp/int(actual.sum()),
                                  precision=tp/(tp+fp) if tp+fp else None)
    else:
        result['violation_metrics']='Not evaluated: no actual negative-slack endpoints'
    return result

def score():
    unscored();method_check()
    seal=json.loads((OUT/'prediction_seal.json').read_text());check_hashes(seal['hashes'])
    d.write(OUT/'labels_opened.json',dict(created_utc=d.utc(),prediction_seal_sha256=d.sha(OUT/'prediction_seal.json'),
       rule='No subsequent model/feature/constraint selection or tuning can preserve independence of these circuits'))
    combined=[]; rows={}
    for name in NAMES:
        folder=OUT/name
        tcl=f'''read_liberty {d.LIB}
read_verilog {folder}/post_repair.v
link_design {name}
read_sdc {SOURCES/name}/constraint.sdc
source {PROFILE}
read_spef {folder}/post_repair.spef
check_setup -verbose
report_checks -path_delay max -group_path_count 100000 -endpoint_path_count 1 -format json -digits 9 > {folder}/reference_checks.json
report_check_types -max_capacitance -max_slew -violators -digits 6 > {folder}/electrical.rpt
puts REFERENCE_SAVED
exit
'''
        (folder/'score.tcl').write_text(tcl)
        stage(folder,'opensta',[str(STA),'-no_init','-exit',str(folder/'score.tcl')],'REFERENCE_SAVED')
        checks=json.loads((folder/'reference_checks.json').read_text())['checks']
        accepted=[];excluded=[]
        for c in checks:
            if c['path_type']=='max' and (c['type']=='output_delay' or (c['type']=='check' and c['endpoint'].endswith('/D'))):
                node='port:'+c['endpoint'] if c['type']=='output_delay' else c['endpoint'][:-2]
                accepted.append(dict(node=node,slack_ns=float(c['slack'])*1e9))
            else:excluded.append(dict(type=c['type'],endpoint=c['endpoint'],path_type=c['path_type']))
        reference=pd.DataFrame(accepted)
        pred=pd.read_csv(folder/'prediction/predictions.csv')
        missing=sorted(set(reference.node)-set(pred.node));without_reference=sorted(set(pred.node)-set(reference.node))
        coverage=dict(predicted=len(pred),reference=len(reference),missing_predictions=missing,
                      expected_without_reference=without_reference,excluded_checks=excluded,
                      duplicate_reference_endpoints=reference.node[reference.node.duplicated()].tolist())
        d.write(folder/'coverage.json',coverage)
        d.require(not missing and not without_reference and reference.node.is_unique and pred.node.is_unique,'Endpoint coverage mismatch; see coverage.json')
        table=pred.merge(reference,on='node',validate='one_to_one');table.insert(0,'design',name)
        d.require(np.isfinite(table.slack_ns).all(),'Non-finite reference labels')
        table['error_ns']=table.predicted_slack_ns-table.slack_ns
        table.to_csv(folder/'scored_predictions.csv',index=False)
        rows[name]=metrics(table);combined.append(table)
        rows[name]['electrical_violations']=(folder/'electrical.rpt').read_text().count('(VIOLATED)')
        print(name,json.dumps(rows[name]),flush=True)
    table=pd.concat(combined,ignore_index=True)
    table.to_csv(OUT/'scored_predictions.csv',index=False)
    table.assign(abs_error_ns=abs(table.error_ns)).sort_values('abs_error_ns',ascending=False).head(20).to_csv(OUT/'worst_errors.csv',index=False)
    check_hashes(seal['hashes']);method_check()
    check_hashes(json.loads((OUT/'preserved_hashes.json').read_text()))
    result=dict(completed_utc=d.utc(),per_design=rows,pooled=metrics(table),
                prediction_seal_sha256=d.sha(OUT/'prediction_seal.json'),protected_and_local_gnn_files_unchanged=True,
                scope='Independent timing-label evaluation on two newly authored circuits; same-library limited sample, not external benchmark generalization')
    d.write(OUT/'summary.json',result); print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['freeze','prepare','predict','score']);a=ap.parse_args()
    {'freeze':freeze,'prepare':prepare,'predict':predictions,'score':score}[a.stage]()
