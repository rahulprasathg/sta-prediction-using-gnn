from pathlib import Path
import numpy as np
import pandas as pd
import pin_timing_features as f

def table(value, axis1='input_net_transition',axis2='total_output_net_capacitance'):
 return (np.array([0.,1.]),np.array([0.,2.]),np.full((2,2),value),axis1,axis2)
def arc(related,kind,sense,rise,fall):
 return dict(related=related,kind=kind,sense=sense,cell_rise=table(rise),cell_fall=table(fall),rise_transition=table(.04),fall_transition=table(.04))
buf=arc('A','combinational','positive_unate',0.,0.)
buf['cell_rise']=(np.array([0.,1.]),np.array([0.,2.]),np.array([[0.,.02],[0.,.02]]),'input_net_transition','total_output_net_capacitance')
buf['cell_fall']=(np.array([0.,1.]),np.array([0.,2.]),np.array([[0.,.04],[0.,.04]]),'input_net_transition','total_output_net_capacitance')
tables={'BUF_X1':{'Z':dict(direction='output',arcs=[buf])},'INV_X1':{'A':dict(direction='input',arcs=[]),'ZN':dict(direction='output',arcs=[arc('A','combinational','negative_unate',.1,.2)])},'DFF_X1':{'D':dict(direction='input',arcs=[dict(related='CK',kind='setup_rising',sense='non_unate',rise_constraint=table(.02,'constrained_pin_transition','related_pin_transition'),fall_constraint=table(.02,'constrained_pin_transition','related_pin_transition'))]),'CK':dict(direction='input',arcs=[]),'Q':dict(direction='output',arcs=[arc('CK','rising_edge','non_unate',.03,.04)])}}
cells=[dict(name='i',type='INV_X1',pins={'A':'x','ZN':'a'}),dict(name='r',type='DFF_X1',pins={'D':'a','CK':'clk','Q':'b'}),dict(name='j',type='INV_X1',pins={'A':'b','ZN':'z'})]
g=dict(node_ids=['i','r','j','port:z'],register_indices=[1],edges=[[0,1],[1,2],[2,3]],endpoint_indices=[1,3])
f.parse_cells=lambda _:cells;f.parse_aliases=lambda _:[]
f.read_elmore=lambda *_:({}, {('x','i:A'):0.,('i:ZN','r:D'):0.,('r:Q','j:A'):0.,('j:ZN','z'):0.}, {})
loads={'x':1.,'i:ZN':1.,'r:Q':1.,'j:ZN':1.};f.spef_loads=lambda *_:loads
c=pd.DataFrame({'node':['r','port:z'],'endpoint_clock':['clk','clk']}).set_index('node')
text='input x;\ninput clk;\n';sdc='set_input_delay -clock clk 0.4 [all_inputs -no_clocks]'
a,_=f.extract('gcd',g,text,sdc,c,Path('unused'),tables,{})
np.testing.assert_allclose(a[0,:2],[.52,.61],atol=1e-7);np.testing.assert_allclose(a[1,:2],[.14,.23],atol=1e-7)
np.testing.assert_allclose(a[:,6],[.68,.68],atol=1e-7)
loads['x']=11.;b,_=f.extract('gcd',g,text,sdc,c,Path('unused'),tables,{})
assert b[0,6]>a[0,6];np.testing.assert_array_equal(b[1],a[1])
print('PASS: analytical rise/fall polarity, input-drive loading, setup/uncertainty/output budget, register isolation')
