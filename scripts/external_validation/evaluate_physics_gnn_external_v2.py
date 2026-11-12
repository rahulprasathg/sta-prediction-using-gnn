"""Replay the published physics GNN, then evaluate fixed external inputs."""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np,pandas as pd,joblib,torch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path('/home/rahul/fyp'); O=R/'results/physics_gnn_external_v2'; S=O/'snapshot'
sys.path.insert(0,str(S/'scripts'))
from gnn_head_dropout_model import EndpointGraphSAGE
from gnn_path_data import path_features
from gnn_physics_data import NAMES
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
torch.set_num_threads(4)
assert torch.cuda.is_available()
torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
start=time.monotonic()
folders=sorted((S/'results/gnn_physics_gpu_v1').glob('seed_*/*/model.pt'))
assert len(folders)==39
manifest=json.loads((R/'data/gnn_repaired_v1/manifest.json').read_text())
dev={}
for n,rec in manifest['designs'].items():
 p=R/'data/gnn_repaired_v1'/rec['file']; assert sha(p)==rec['sha256'];dev[n]=json.loads(p.read_text())
cache=R/'results/xgboost_pin_timing_v1/label_free_features.csv'
assert sha(cache)=='29d2f7c830b493fea64131e13dc1e2dc5e8301f6297aef342bdd555bd4be10ff'
physical=pd.read_csv(cache)
def values(g,table):
 ids=[g['node_ids'][i] for i in g['endpoint_indices']]
 assert not table.node.duplicated().any()
 assert set(ids)==set(table.node)
 return table.set_index('node').loc[ids,NAMES].to_numpy(dtype=np.float32)
def infer(g,vals,paths,prep,model,saved):
 for k in ['categorical_names','numeric_names','constraint_names']:assert g[k]==prep['schema'][k],k
 assert prep['pin_timing_names']==NAMES
 x=np.concatenate([prep['categories'].transform(np.asarray(g['node_categories'],dtype=object)),prep['numeric'].transform(np.asarray(g['node_numeric'],dtype=float))],axis=1).astype(np.float32)
 raw=np.asarray(g['endpoint_constraints'],dtype=float)
 cons=np.concatenate([prep['constraints'].transform(raw),prep['path_scaler'].transform(paths),prep['pin_timing_scaler'].transform(vals)],axis=1).astype(np.float32)
 assert np.isfinite(x).all() and np.isfinite(cons).all()
 registers=torch.zeros(len(g['node_ids']),dtype=torch.bool);registers[g['register_indices']]=True
 args=[torch.from_numpy(x),torch.tensor(g['edges'],dtype=torch.long).reshape(-1,2).T.contiguous(),registers,torch.tensor(g['endpoint_indices'],dtype=torch.long),torch.from_numpy(cons)]
 with torch.inference_mode(): correction=model(*[a.cuda() for a in args]).cpu().numpy()*saved['target_scale']+saved['target_center']
 clock=raw[:,g['constraint_names'].index('clock_period_ns')]
 pred=clock-vals[:,6].astype(float)-correction
 assert np.isfinite(pred).all()
 return pred
devpaths={n:path_features(g) for n,g in dev.items()}
models=[]; replay=[]; hashes={str(p):sha(p) for p in (S/'scripts').glob('*.py')}
for i,p in enumerate(folders):
 report=json.loads((p.parent/'metrics.json').read_text())
 for name,digest in report['artifact_hashes'].items():
  q=p.parent/name
  if q.is_file():assert sha(q)==digest,(q,digest)
 prep=joblib.load(p.parent/'preprocessing.joblib'); saved=torch.load(p,map_location='cpu',weights_only=True)
 model=EndpointGraphSAGE(**saved['architecture']).cuda();model.load_state_dict(saved['state_dict']);model.eval()
 n=p.parent.name;g=dev[n];vals=values(g,physical[physical.design.eq(n)])
 pred=infer(g,vals,devpaths[n],prep,model,saved)
 old=pd.read_csv(p.parent/'predictions.csv').set_index('node').loc[[g['node_ids'][j] for j in g['endpoint_indices']]]
 diff=float(np.max(np.abs(pred-old.predicted_slack_ns.to_numpy())))
 assert diff<1e-5,(p,diff)
 replay.append(dict(checkpoint=str(p),max_absolute_difference_ns=diff))
 models.append((p,prep,saved))
 for q in [p,p.parent/'preprocessing.joblib']:hashes[str(q)]=sha(q)
 del model
print('ALL 39 PHYSICS GNN CHECKPOINTS REPLAYED',max(x['max_absolute_difference_ns'] for x in replay),flush=True)
names=['fresh_divider16','fresh_cordic8','fma32','rv32im','router5','fft64']
inputs={}
for n in names:
 root=R/'results'/('independent_validation_v1' if n.startswith('fresh_') else 'external_validation_v1')/n/'prediction'
 for f in ['input_graph.json','physical_features.csv']:inputs[str(root/f)]=sha(root/f)
lock=dict(snapshot_commit=(O/'snapshot_commit.txt').read_text().strip(),scope='Supplementary retrospective evaluation of a separately published frozen physics-assisted GNN. External reference outcomes were already inspected. Equal mean of all 39 fixed checkpoints; no retraining, calibration, or checkpoint selection.',labels_in_inference=False,models=hashes,inputs=inputs,replay=replay)
(O/'method_lock.json').write_text(json.dumps(lock,indent=2))
for n in names:
 out=O/n;assert not out.exists();out.mkdir()
 root=R/'results'/('independent_validation_v1' if n.startswith('fresh_') else 'external_validation_v1')/n/'prediction'
 g=json.loads((root/'input_graph.json').read_text());assert 'target_slack_ns' not in g
 vals=values(g,pd.read_csv(root/'physical_features.csv'));paths=path_features(g)
 members={}
 print(n,'physics GNN inference',flush=True)
 for i,(p,prep,saved) in enumerate(models):
  model=EndpointGraphSAGE(**saved['architecture']).cuda();model.load_state_dict(saved['state_dict']);model.eval()
  members[p.parent.parent.name+'/'+p.parent.name]=infer(g,vals,paths,prep,model,saved)
  del model
 ids=[g['node_ids'][i] for i in g['endpoint_indices']]
 pd.DataFrame(dict(node=ids,predicted_slack_ns=np.mean(np.stack(list(members.values())),axis=0))).to_csv(out/'predictions.csv',index=False)
 pd.DataFrame(dict(node=ids,**members)).to_csv(out/'member_predictions.csv',index=False)
 print(n,'PREDICTIONS SAVED',len(ids),flush=True)
seal={str(p):sha(p) for p in O.glob('*/predictions.csv')}
(O/'prediction_seal.json').write_text(json.dumps(seal,indent=2))
# Labels are accessed only after all six new prediction files are sealed.
oldpath=O/'reference_endpoints.csv'
old=pd.read_csv(oldpath); old['model']='xgboost'; rows=[]
for n in names:
 ref=old[old.design.eq(n)&old.model.eq('xgboost')][['node','slack_ns']]
 pred=pd.read_csv(O/n/'predictions.csv')
 assert set(ref.node)==set(pred.node) and not ref.node.duplicated().any()
 g=ref.merge(pred,on='node',validate='one_to_one');g.insert(0,'design',n);g.insert(1,'model','physics_gnn_ensemble');rows.append(g)
xgbrows=[]
for n in names:
 root=R/'results'/('independent_validation_v1' if n.startswith('fresh_') else 'external_validation_v1')/n/'prediction'
 x=pd.read_csv(root/'predictions.csv'); ref=old[old.design.eq(n)][['node','slack_ns']]; x=ref.merge(x,on='node',validate='one_to_one'); x['design']=n; x['model']='xgboost'; xgbrows.append(x)
rows.append(pd.concat(xgbrows,ignore_index=True))
df=pd.concat(rows,ignore_index=True);df.to_csv(O/'endpoint_results.csv',index=False)
def metric(g):
 y=g.slack_ns.to_numpy();p=g.predicted_slack_ns.to_numpy();e=p-y;a=np.abs(e);ss=np.sum((y-y.mean())**2);actual=y<0;pred=p<0
 tp=int(np.sum(actual&pred));fn=int(np.sum(actual&~pred));fp=int(np.sum(~actual&pred));tn=int(np.sum(~actual&~pred))
 return dict(endpoints=len(y),r2=1-np.sum(e**2)/ss if ss else np.nan,mae_ns=a.mean(),median_absolute_error_ns=np.median(a),rmse_ns=np.sqrt(np.mean(e**2)),within_0_1_ns_pct=100*np.mean(a<=.1),within_0_2_ns_pct=100*np.mean(a<=.2),tp=tp,fn=fn,fp=fp,tn=tn,recall=tp/(tp+fn) if tp+fn else np.nan,precision=tp/(tp+fp) if tp+fp else np.nan)
per=pd.DataFrame([dict(design=n,model=m,**metric(g)) for (n,m),g in df.groupby(['design','model'])]);per.to_csv(O/'metrics_per_circuit.csv',index=False)
pooled=pd.DataFrame([dict(model=m,**metric(g)) for m,g in df.groupby('model')]);pooled.to_csv(O/'metrics_pooled.csv',index=False)
labels=['Divider','CORDIC','FMA32','RV32IM','Router','FFT64']; keys=['xgboost','physics_gnn_ensemble']; colors=['#167DAD','#E28743'];titles=['XGBoost','Physics-assisted GNN ensemble']
fig,axes=plt.subplots(1,2,figsize=(16,6))
for ax,key,title in zip(axes,['r2','median_absolute_error_ns'],['R² (higher is better)','Median absolute error (ns; lower is better)']):
 for j,m in enumerate(keys):
  v=per[per.model.eq(m)].set_index('design').loc[names,key].to_numpy();bars=ax.bar(np.arange(6)+(j-.5)*.36,v,.36,color=colors[j],label=titles[j])
  for b,a in zip(bars,v):ax.annotate(f'{a:.4f}',(b.get_x()+b.get_width()/2,a),xytext=(0,4 if a>=0 else -12),textcoords='offset points',ha='center',fontsize=8)
 ax.set_title(title);ax.set_xticks(np.arange(6),labels);ax.legend(fontsize=9);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.margins(y=.2)
fig.suptitle('Six-circuit supplementary evaluation: correct physics-assisted GNN',fontsize=17)
fig.text(.5,.02,'Frozen models; retrospective evaluation. Same circuits, endpoint coverage and OpenSTA references.',ha='center',fontsize=10)
fig.tight_layout(rect=(0,.05,1,.94));fig.savefig(O/'r2_median_comparison.png',dpi=180);plt.close(fig)
for m,title in zip(keys,titles):
 fig,axes=plt.subplots(2,4,figsize=(14,8));table=per[per.model.eq(m)].set_index('design')
 for ax,n in zip(axes.flat,names+['ALL_SIX']):
  row=pooled.set_index('model').loc[m] if n=='ALL_SIX' else table.loc[n];mat=np.array([[row.tn,row.fp],[row.fn,row.tp]],dtype=int);ax.imshow(mat,cmap='Blues')
  for (i,j),v in np.ndenumerate(mat):ax.text(j,i,f'{v:,}',ha='center',va='center',color='white' if v>mat.max()/2 else 'black')
  ax.set_title(n);ax.set_xticks([0,1],['Safe','Violation']);ax.set_yticks([0,1],['Safe','Violation']);ax.set_xlabel('Predicted');ax.set_ylabel('Actual')
 axes.flat[-1].axis('off');fig.suptitle(title+' — confusion matrices (slack < 0 ns)',fontsize=16);fig.tight_layout(rect=(0,0,1,.94));fig.savefig(O/(m+'_confusion_matrices.png'),dpi=160);plt.close(fig)
for p,h in {**hashes,**inputs,**seal}.items():assert sha(p)==h
(O/'completion_audit.json').write_text(json.dumps(dict(seconds=time.monotonic()-start,reference_source_sha256=sha(oldpath),replay_passed=39,training_performed=False,outputs={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file() and 'snapshot' not in p.parts}),indent=2))
print(per.to_string(index=False),flush=True);print('POOLED\n',pooled.to_string(index=False),flush=True)
print('COMPLETE',round(time.monotonic()-start,1),'seconds',flush=True)
