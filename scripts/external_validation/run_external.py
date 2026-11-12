"""External four-design evaluation; reuse frozen predictor, never refit."""
import sys,json,subprocess,hashlib
from pathlib import Path
R=Path('/home/rahul/fyp');sys.path.insert(0,str(R/'scripts/independent_validation'))
import deployment as d
import workflow as w
O=R/'results/external_validation_v1';S=R/'validation/external_v1'
NAMES=['rv32im','fft64','fma32','router5']
w.OUT=O;w.SOURCES=O;w.NAMES=NAMES;w.MODEL=R/'results/independent_validation_v1/deployment'

def setup():
 w.unscored()
 assert not (O/"method_lock.json").exists(),"Method already frozen"
 for name in NAMES:
  folder=O/name
  assert (folder/'mapped.v').exists(),name+' synthesis incomplete'
  info=json.loads((folder/'source_manifest.json').read_text())
  sdc=(S/name/'constraint.sdc').read_text().replace('current_design '+info['top'],'current_design '+name)
  (folder/'constraint.sdc').write_text(sdc)
  script=f'read_verilog {folder}/mapped.v\nrename {info["top"]} {name}\nwrite_verilog -noattr {folder}/flow_input.v\n'
  (folder/'rename.ys').write_text(script)
  w.stage(folder,'rename',['yosys','-Q','-T','-s',str(folder/'rename.ys')])
 files=list((R/'scripts/independent_validation').glob('*.py'))+list((R/'scripts/pin_timing').glob('*.py'))
 files+=list((R/'scripts/external_validation').glob('*.py'))
 files += [R/'scripts'/n for n in ['gnn_data.py','parse_netlist.py','build_graph.py','build_endpoint_graph.py','extract_structural_features.py','extract_structural_features_v3.py','prepare_gnn_dataset.py']]
 files += [p for p in S.rglob('*') if p.is_file()]
 files += [p for name in NAMES for p in [O/name/'flow_input.v',O/name/'constraint.sdc']]
 files += [R/'results/independent_validation_v1/fresh_divider16/prepare.tcl']
 files += list(w.MODEL.iterdir())+[w.PROFILE,d.LIB,R/'technology/nangate45/setRC.tcl']
 files += list((R/'technology/nangate45/lef').glob('*.lef'))
 preserved=json.loads((R/'results/independent_validation_v1/preserved_hashes.json').read_text())
 for p in (R/'results/independent_validation_v1').rglob('*'):
  if p.is_file():preserved[str(p)]=d.sha(p)
 d.write(O/'preserved_hashes.json',preserved)
 d.write(O/'method_lock.json',dict(created_utc=d.utc(),hashes={str(p):d.sha(p) for p in sorted(set(files))},
  policy='Unchanged model trained on 13 development circuits; no retraining or tuning. All four datasets sealed before any labels. 2 ns period, 0.4 ns I/O fixed for all. No timing-based source selection.',
  provenance='User confirmed no prior use/inspection of all four sources. CPU/FFT/router upstream sources pinned; official HardFloat Release 1 with registered IEEE binary32 wrapper.',
  limitations='Timing prediction evaluation, not full CPU ISA/FFT/router functional certification. RTL synthesis compatibility transformations and failed preparations retained. OpenROAD electrical repair internally uses timing; logs excluded from model inputs.'))
 print('EXTERNAL_METHOD_FROZEN',d.sha(O/'method_lock.json'),flush=True)

def physical(selected):
 w.unscored();w.method_check()
 assert selected in NAMES,"Unknown circuit"
 for name in [selected]:
  folder=O/name
  template=(R/'results/independent_validation_v1/fresh_divider16/prepare.tcl').read_text()
  template=template.replace(str(R/'results/independent_validation_v1/fresh_divider16'),str(folder))
  template=template.replace(str(R/'validation/independent_v1/fresh_divider16'),str(folder))
  template=template.replace('link_design fresh_divider16','link_design '+name).replace('/mapped.v','/flow_input.v')
  (folder/'prepare.tcl').write_text(template)
  print(name,'physical preparation',flush=True)
  record={'physical_preparation':w.stage(folder,'prepare',['openroad','-no_init','-exit',str(folder/'prepare.tcl')],'PHYSICAL_INPUTS_SAVED')}
  proof=[]
  for p,label in [(folder/'flow_input.v','gold'),(folder/'post_repair.v','gate')]:
   proof += [f'read_liberty -ignore_miss_func {d.LIB}',f'read_verilog {p}',f'prep -top {name} -flatten',f'rename {name} {label}',f'design -stash {label}']
  proof += ['design -copy-from gold -as gold gold','design -copy-from gate -as gate gate','equiv_make gold gate equiv','hierarchy -top equiv','equiv_simple -short','equiv_simple','equiv_status -assert']
  (folder/'equivalence.ys').write_text('\n'.join(proof)+'\n')
  record['equivalence']=w.stage(folder,'equivalence',['yosys','-Q','-T','-s',str(folder/'equivalence.ys')],'Equivalence successfully proven!')
  d.write(folder/'preparation_audit.json',record);print(name,'physical and equivalence passed',flush=True)

def score():
 # Scoring algorithm is unchanged; replace only the descriptive scope text in
 # the result after evaluation. Model, predictions and labels are immutable.
 w.score()
 summary=json.loads((O/'summary.json').read_text())
 summary['scope']='Locked external four-design validation: RV32IM CPU, 64-point FFT, registered HardFloat FMA32, five-port two-VC router; same Nangate45 ideal-clock placement-RC flow.'
 d.write(O/'summary.json',summary)

if __name__=='__main__':
 stage=sys.argv[1]
 if stage=="physical":
  assert len(sys.argv)==3,"Specify exactly one circuit"
  physical(sys.argv[2])
 else:
  {'setup':setup,'predict':w.predictions,'score':score}[stage]()
