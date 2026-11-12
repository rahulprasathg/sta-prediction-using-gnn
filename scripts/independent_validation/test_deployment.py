"""Development-only parity and fail-closed checks, before new-circuit scoring."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import deployment as d

profile=(d.ROOT/'constraints/benchmark_v1/profile.tcl').read_text()
sdc='current_design gcd\ncreate_clock -name clk -period 2.0 [get_ports clk]\nset_input_delay -clock clk 0.4 [all_inputs -no_clocks]\nset_output_delay -clock clk 0.4 [all_outputs]\n'
config=d.parse_sdc(sdc,profile)
for extra in ['set_false_path -from [get_ports rst]', 'create_generated_clock -name divided -divide_by 2 [get_ports clk]',
              'set_multicycle_path 2', 'source untrusted.tcl', 'set_input_delay -clock clk 1 [all_inputs -no_clocks]',
              'set_propagated_clock [get_clocks *]']:
    try:d.parse_sdc(sdc+extra+'\n',profile)
    except ValueError:pass
    else:raise AssertionError('Unsupported command accepted: '+extra)
graphs=d.load_graphs(); old=graphs['gcd']; schema={k:old[k] for k in d.SCHEMA_KEYS}
netlist=d.ROOT/'results/electrical_repair/gcd/post_repair.v'
new,cons,audit=d.make_graph(netlist,config,schema)
for key in ['node_ids','categorical_names','numeric_names','node_categories','node_numeric','edges','register_indices','endpoint_indices','constraint_names','endpoint_constraints']:
    assert new[key]==old[key],key
assert 'target_slack_ns' not in new
physical,stats=d.physics.extract('arbitrary_unseen_name',new,netlist.read_text(),sdc,cons,
    d.ROOT/'results/electrical_repair/gcd/post_repair.spef',d.physics.read_pin_tables(),d.read_liberty(d.LIB),config)
cache=pd.read_csv(d.ROOT/'results/xgboost_pin_timing_v1/label_free_features.csv')
ids=[new['node_ids'][i] for i in new['endpoint_indices']]
expected=cache[cache.design=='gcd'].set_index('node').loc[ids,d.physics.NAMES].to_numpy(np.float32)
np.testing.assert_allclose(physical,expected,rtol=0,atol=2e-6)
from gnn_data import fit_preprocessing
try:fit_preprocessing(graphs,d.DESIGNS,expected_design_count=13)
except ValueError:pass
else:raise AssertionError('Historical guard weakened')
print(json.dumps(dict(status='passed',development_design='gcd',endpoints=len(ids),
    graph_and_constraint_parity='exact',physical_max_difference_ns=float(abs(physical-expected).max()),
    unknown_sdc_rejected=True,historical_preprocessing_guard='unchanged',new_labels_read=False)))
