"""Label-free pin-specific Liberty/SPEF timing features. No STA reports or labels."""
import re
import math
from collections import deque
from fnmatch import fnmatchcase
import numpy as np
from xgboost_pinload_experiment import LIB, groups, parse_cells, parse_aliases, UnionFind, read_liberty
from extract_constraint_features import configuration
from spef_elmore import read_elmore

NAMES=['pin_arrival_rise_ns','pin_arrival_fall_ns','pin_slew_rise_ns','pin_slew_fall_ns','pin_setup_rise_ns','pin_setup_fall_ns','pin_physical_residual_ns','pin_output_budget_ns']

def field(body,key,default=None):
 m=re.search(r'\b'+key+r'\s*:\s*(?:"([^"]*)"|([^;]+))\s*;',body)
 return (m[1] if m[1] is not None else m[2].strip()) if m else default

def read_pin_tables():
 text=re.sub(r'/\*.*?\*/','',LIB.read_text(),flags=re.S); templates=dict(groups(text,'lu_table_template')); cells={}
 for cell,body in groups(text,'cell'):
  pins={}
  for pin,pbody in groups(body,'pin'):
   arcs=[]
   for _,timing in groups(pbody,'timing'):
    arc={'related':field(timing,'related_pin'),'sense':field(timing,'timing_sense','non_unate'),'kind':field(timing,'timing_type','combinational')}
    if not (arc['kind'].startswith('combinational') or arc['kind'].startswith('setup_') or arc['kind'] in ['rising_edge','falling_edge']):continue
    for kind in ['cell_rise','cell_fall','rise_transition','fall_transition','rise_constraint','fall_constraint']:
     items=list(groups(timing,kind))
     if not items:continue
     assert len(items)==1
     template,table=items[0]; axes=[]
     for axis in [1,2]:
      m=re.search(r'index_'+str(axis)+r'\s*\(\s*"([^"]+)"',table); assert m
      axes.append(np.fromstring(m[1],sep=','))
     z=np.array([np.fromstring(row,sep=',') for row in re.findall(r'"([^"]+)"',re.search(r'values\s*\((.*?)\)\s*;',table,re.S)[1])])
     assert z.shape==(len(axes[0]),len(axes[1]))
     arc[kind]=(axes[0],axes[1],z,field(templates[template],'variable_1'),field(templates[template],'variable_2'))
    if any(k in arc for k in ['cell_rise','cell_fall','rise_constraint','fall_constraint']):arcs.append(arc)
   pins[pin]={'direction':field(pbody,'direction'),'arcs':arcs}
  cells[cell]=pins
 return cells

def lookup(t,x,y):
 # Bilinear interpolation with boundary-interval linear extrapolation, as NLDM tables require.
 a,b,z,_,_=t; i=max(0,min(len(a)-2,int(np.searchsorted(a,x))-1)); j=max(0,min(len(b)-2,int(np.searchsorted(b,y))-1))
 u=(x-a[i])/(a[i+1]-a[i]); v=(y-b[j])/(b[j+1]-b[j])
 return float((1-u)*((1-v)*z[i,j]+v*z[i,j+1])+u*((1-v)*z[i+1,j]+v*z[i+1,j+1]))

def table_value(t,values):return lookup(t,values[t[3]],values[t[4]])

def input_domains(text,sdc,uf,clocks):
 ports=[]
 for hi,lo,name in re.findall(r'^\s*input\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;',text,re.M):
  ports.extend([f'{name}[{i}]' for i in range(min(int(hi),int(lo)),max(int(hi),int(lo))+1)] if hi else [name])
 commands=re.sub(r'#[^\n]*','',sdc).replace('\\\n',' '); excluded=set(clocks)
 for p in re.findall(r'set_false_path\s+-from\s+\[get_ports\s+([^\]]+)\]',commands):
  excluded.update(n for n in ports if any(n==pat or fnmatchcase(n,pat) for pat in p.strip('{} ').split()))
 domains={c:i for i,c in enumerate(clocks)}; result={}
 for cmd in re.findall(r'set_input_delay\b.*?(?:\[all_inputs\s+-no_clocks\]|\[get_ports\s+(?:\{[^}]*\}|[^\]]+)\])',commands,re.S):
  clock=re.search(r'-clock\s+(\S+)',cmd)[1]; assert clock in domains
  pats=None if '[all_inputs' in cmd else re.search(r'\[get_ports\s+(.+)\]',cmd,re.S)[1].strip('{} ').split()
  for p in ports:
   if p not in excluded and (pats is None or any(p==pat or fnmatchcase(p,pat) for pat in pats)):
    result.setdefault(uf.find(p),set()).add(domains[clock])
 return result,domains

def spef_loads(path,lib):
 loads={}
 for block in path.read_text().split('*D_NET ')[1:]:
  lines=block.splitlines(); cap=float(lines[0].split()[1]); roots=[]; section=None
  for line in lines[1:]:
   p=line.split()
   if not p:continue
   if p[0] in ['*CONN','*CAP','*RES','*END']:section=p[0];continue
   if section!='*CONN':continue
   driver=(p[0]=='*I' and p[2]=='O') or (p[0]=='*P' and p[2]=='I')
   if driver:roots.append(p[1])
   elif p[0]=='*I':cap+=lib[p[p.index('*D')+1]]['pins'][p[1].rsplit(':',1)[1]]['cap']
   else:cap+=3.898636
  assert len(roots)==1; loads[roots[0]]=cap
 return loads

def extract(design,g,text,sdc,constraints,spef,tables,lib):
 clocks,_,budget,outbudget=configuration(design); uf=UnionFind()
 for a,b in parse_aliases(text):uf.union(a,b)
 inputs,domains=input_domains(text,sdc,uf,clocks); nd=len(domains); cells={c['name']:c for c in parse_cells(text)}
 _,wire,_=read_elmore(spef,lib); loads=spef_loads(spef,lib); sink_sources={}
 for (source,sink),delay in wire.items():
  assert sink not in sink_sources; sink_sources[sink]=(source,delay)
 states={}; stats={'mapped_sinks':len(sink_sources),'cell_arcs':0,'unreachable_endpoints':0}
 def blank():return np.full((nd,2),-np.inf),np.zeros(2)
 def in_state(pin):
  if pin not in sink_sources:return blank()
  source,tau=sink_sources[pin]
  if source not in states:return blank()
  arrival,slew=states[source]
  # RC first-moment approximation; primary-input wire uses exponential 50% threshold.
  delay=tau if ':' in source else math.log(2)*tau
  return arrival+delay,slew+math.log(.7/.3)*tau
 buf=[a for a in tables['BUF_X1']['Z']['arcs'] if a['related']=='A' and a['kind']=='combinational']; assert len(buf)==1
 for root,load in loads.items():
  if ':' in root or uf.find(root) not in inputs:continue
  a,s=blank()
  for rf,(dk,sk) in enumerate([('cell_rise','rise_transition'),('cell_fall','fall_transition')]):
   extra=lookup(buf[0][dk],.04,load)-lookup(buf[0][dk],.04,0.)
   s[rf]=max(0.,lookup(buf[0][sk],.04,load))
   for d in inputs[uf.find(root)]:a[d,rf]=budget+extra
  states[root]=(a,s)
 ids=g['node_ids']; regs=set(g['register_indices']); degree=np.zeros(len(ids),dtype=int); successors=[[] for _ in ids]
 for i,j in g['edges']:
  if j not in regs:degree[j]+=1;successors[i].append(j)
 queue=deque(np.flatnonzero(degree==0)); seen=0
 while queue:
  i=int(queue.popleft()); name=ids[i]; seen+=1
  if name in cells:
   cell=cells[name]; typ=cell['type']
   for output in cell['pins']:
    if tables[typ][output]['direction']!='output':continue
    root=name+':'+output; load=loads.get(root,0.); oa,os=blank()
    for arc in tables[typ][output]['arcs']:
     if i in regs:
      if arc['kind'] not in ['rising_edge','falling_edge']:continue
      ia,isl=blank(); d=domains[constraints.loc[name,'endpoint_clock']]; ia[d,:]=0.;isl[:]=.04
     else:
      if not arc['kind'].startswith('combinational'):continue
      ia,isl=in_state(name+':'+arc['related'])
     for rf,(dk,sk) in enumerate([('cell_rise','rise_transition'),('cell_fall','fall_transition')]):
      if dk not in arc or sk not in arc:continue
      irfs=[0] if i in regs else ([rf] if arc['sense']=='positive_unate' else ([1-rf] if arc['sense']=='negative_unate' else [0,1]))
      for irf in irfs:
       if not np.isfinite(ia[:,irf]).any():continue
       delay=max(0.,lookup(arc[dk],isl[irf],load)); slew=max(0.,lookup(arc[sk],isl[irf],load))
       oa[:,rf]=np.maximum(oa[:,rf],ia[:,irf]+delay);os[rf]=max(os[rf],slew);stats['cell_arcs']+=1
    states[root]=(oa,os)
  for j in successors[i]:
   degree[j]-=1
   if degree[j]==0:queue.append(j)
 assert seen==len(ids), 'Combinational cycle'
 rows=[]
 for i in g['endpoint_indices']:
  name=ids[i]; domain=domains[constraints.loc[name,'endpoint_clock']]; isport=name.startswith('port:'); pin=name[5:] if isport else name+':D'
  arrival,slew=in_state(pin); a=arrival[domain]; setup=np.zeros(2)
  if not isport:
   typ=cells[name]['type']
   for arc in tables[typ]['D']['arcs']:
    if not arc['kind'].startswith('setup_'):continue
    for rf,key in enumerate(['rise_constraint','fall_constraint']):
     if key in arc:
      val=table_value(arc[key],{'related_pin_transition':.04,'constrained_pin_transition':slew[rf]})
      setup[rf]=max(setup[rf],val)
  if not np.isfinite(a).any():stats['unreachable_endpoints']+=1
  clean=np.where(np.isfinite(a),a,0.); ob=outbudget if isport else 0.
  residual=float(np.max(np.where(np.isfinite(a),a+setup,-np.inf)))+.05+ob
  rows.append([*clean,*slew,*setup,residual,ob])
 out=np.asarray(rows,dtype=np.float32)
 assert stats['unreachable_endpoints']==0,(design,stats)
 assert out.shape==(len(g['endpoint_indices']),len(NAMES)) and np.isfinite(out).all()
 return out,stats

def tests(tables):
 t=(np.array([0.,1.]),np.array([0.,2.]),np.array([[0.,2.],[2.,4.]]),'x','y')
 assert abs(lookup(t,.5,1.)-2.)<1e-12 and abs(lookup(t,2.,4.)-8.)<1e-12
 for cell in ['BUF_X1','INV_X1','DFF_X1']:
  for pin in tables[cell].values():
   for arc in pin['arcs']:
    for key,value in arc.items():
     if isinstance(value,tuple):
      a,b,z,_,_=value
      assert abs(lookup(value,a[2],b[2])-z[2,2])<1e-12
 assert any(a['sense']=='negative_unate' for a in tables['INV_X1']['ZN']['arcs'])
 print('PASS: table interpolation, extrapolation, Liberty grid replay and inverter polarity',flush=True)
