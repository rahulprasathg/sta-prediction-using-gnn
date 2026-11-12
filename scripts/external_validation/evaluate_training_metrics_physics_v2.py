"""Frozen-model resubstitution evaluation; never trains or changes models."""
from pathlib import Path
import sys, json, hashlib, time
import numpy as np
import pandas as pd
import joblib, torch, xgboost as xgb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path('/home/rahul/fyp')
sys.path[:0]=[str(R/'scripts/independent_validation'),str(R/'scripts')]
import deployment as d
from gnn_data import load_graphs
sys.path.insert(0,str(R/"results/physics_gnn_external_v2/snapshot/scripts"))
from gnn_physics_data import tensorize, NAMES
from gnn_head_dropout_model import EndpointGraphSAGE
O=R/'results/training_metrics_physics_v2'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
start=time.monotonic()
assert torch.cuda.is_available()
torch.set_num_threads(4)
assert not O.exists(), 'Existing run: inspect before resuming'
graphs=load_graphs()
deploy=R/'results/independent_validation_v1/deployment'
audit=json.loads((deploy/'training_audit.json').read_text())
protocol=json.loads((deploy/'training_protocol.json').read_text())
assert sha(deploy/'model.ubj')==audit['model_sha256']
assert sha(deploy/'preprocessing.joblib')==audit['preprocessing_sha256']
cache_path=R/'results/xgboost_pin_timing_v1/label_free_features.csv'
assert sha(cache_path)==protocol['cache_sha256']
folders=sorted((R/'results/physics_gnn_external_v2/snapshot/results/gnn_physics_gpu_v1').glob('seed_*/*/model.pt'))
assert len(folders)==39
input_hashes={str(p):sha(p) for p in [deploy/'model.ubj',deploy/'preprocessing.joblib',cache_path,R/'data/repaired_v1/endpoints.csv',R/'data/gnn_repaired_v1/manifest.json',Path(__file__)]}
for p in folders:
 for q in [p,p.parent/'preprocessing.joblib']:
  report=json.loads((p.parent/'metrics.json').read_text()); assert sha(q)==report['artifact_hashes'][q.name],str(q)
  input_hashes[str(q)]=sha(q)
O.mkdir()
(O/'protocol.json').write_text(json.dumps(dict(scope='Training resubstitution only; not held-out performance. GNN uses each of 39 checkpoints on its own 12 training designs, never the held-out design. Pooled GNN counts repeat endpoints across checkpoints; not 708696 independent endpoints. Not ensemble training performance.',gpu=torch.cuda.get_device_name(0),hashes=input_hashes),indent=2))
def frame(design,model,checkpoint,nodes,y,pred):
 assert len(y)==len(pred)==len(nodes) and np.isfinite(pred).all()
 return pd.DataFrame(dict(design=design,model=model,checkpoint=checkpoint,node=nodes,slack_ns=y,predicted_slack_ns=pred))
parts=[]
prep=joblib.load(deploy/'preprocessing.joblib')
model=xgb.Booster(); model.load_model(deploy/'model.ubj'); model.set_param({'device':'cuda:0','nthread':4})
cache=pd.read_csv(cache_path)
for name in d.DESIGNS:
 g=graphs[name]; ids=[g['node_ids'][i] for i in g['endpoint_indices']]
 physical=cache[cache.design.eq(name)].set_index('node').loc[ids,d.physics.NAMES].to_numpy(dtype=np.float32)
 x=np.column_stack([d.features(g,prep,d.path_baseline(g)),physical])
 clock=np.asarray(g['endpoint_constraints'])[:,g['constraint_names'].index('clock_period_ns')]
 pred=clock-physical[:,6].astype(float)-d.predict(model,x)
 parts.append(frame(name,'xgboost','deployment',ids,g['target_slack_ns'],pred))
pd.concat(parts).to_csv(O/'xgboost_training_predictions.csv',index=False)
print('XGBoost complete: 19686 training endpoints',flush=True)
gnn_parts=[]
for index,path in enumerate(folders):
 folder=path.parent; report=json.loads((folder/'metrics.json').read_text())
 names=[n for n in sorted(graphs) if n!=folder.name]; assert len(names)==12
 prep=joblib.load(folder/'preprocessing.joblib')
 assert sorted(prep['train_designs'])==sorted(names)
 checkpoint=torch.load(path,map_location='cpu',weights_only=True)
 model=EndpointGraphSAGE(**checkpoint['architecture']).cuda()
 model.load_state_dict(checkpoint['state_dict']); model.eval()
 member=[]
 for name in names:
  g=graphs[name]; ids=[g['node_ids'][i] for i in g['endpoint_indices']]; g['pin_timing_features']=cache[cache.design.eq(name)].set_index('node').loc[ids,NAMES].to_numpy(dtype=np.float32)
  batch=tensorize(g,prep)
  inputs={k:v.cuda() for k,v in batch['inputs'].items()}
  with torch.inference_mode(): residual=model(**inputs).cpu().numpy().astype(float)
  pred=batch['slack_reference_ns']-(residual*checkpoint['target_scale']+checkpoint['target_center'])
  member.append(frame(name,'gnn_checkpoint',str(folder.relative_to(R/'results/physics_gnn_external_v2/snapshot/results/gnn_physics_gpu_v1')),batch['endpoint_names'],batch['slack_ns'],pred))
  del inputs,batch
 joined=pd.concat(member,ignore_index=True)
 assert len(joined)==sum(len(graphs[n]['endpoint_indices']) for n in names)
 gnn_parts.append(joined)
 del model
 print(f'GNN checkpoint {index+1}/39 complete: {folder.parent.name}/{folder.name}',flush=True)
gnn=pd.concat(gnn_parts,ignore_index=True)
gnn.to_csv(O/'gnn_checkpoint_training_predictions.csv',index=False)
all_rows=pd.concat(parts+[gnn],ignore_index=True)
def metrics(g):
 y=g.slack_ns.to_numpy(); p=g.predicted_slack_ns.to_numpy(); e=p-y; denom=np.sum((y-y.mean())**2)
 a=y<0; b=p<0
 return dict(prediction_rows=len(g),r2=1-np.sum(e*e)/denom if denom else np.nan,median_absolute_error_ns=np.median(np.abs(e)),tp=int(np.sum(a&b)),fn=int(np.sum(a&~b)),fp=int(np.sum(~a&b)),tn=int(np.sum(~a&~b)))
per=pd.DataFrame([dict(design=n,model=m,**metrics(g)) for (n,m),g in all_rows.groupby(['design','model'])])
pooled=pd.DataFrame([dict(model=m,**metrics(g)) for m,g in all_rows.groupby('model')])
checkpoints=pd.DataFrame([dict(checkpoint=c,**metrics(g)) for c,g in gnn.groupby('checkpoint')])
per.to_csv(O/'metrics_per_design.csv',index=False); pooled.to_csv(O/'metrics_pooled.csv',index=False); checkpoints.to_csv(O/'metrics_per_gnn_checkpoint.csv',index=False)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
names=d.DESIGNS; colors=['#167DAD','#E28743']; models=['xgboost','gnn_checkpoint']; labels=['XGBoost deployment','Physics GNN checkpoint training predictions (pooled)']
fig,axes=plt.subplots(2,1,figsize=(14,9))
for ax,key,title in zip(axes,['r2','median_absolute_error_ns'],['Training R² (higher is better)','Training median absolute error (ns; lower is better)']):
 for j,m in enumerate(models):
  vals=per[per.model.eq(m)].set_index('design').loc[names,key]
  ax.bar(np.arange(13)+(j-.5)*.36,vals,.36,label=labels[j],color=colors[j])
 ax.set_xticks(np.arange(13),names,rotation=20); ax.set_title(title); ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True); ax.legend(fontsize=9)
fig.suptitle('Training-set performance — frozen models, no retraining',fontsize=17)
fig.text(.5,.015,'GNN: each checkpoint evaluated only on its own 12 training circuits; repeated endpoints pooled across checkpoints. Not ensemble/test performance.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.04,1,.95)); fig.savefig(O/'training_r2_median.png',dpi=180); plt.close(fig)
def cm(ax,row,title):
 matrix=np.array([[row.tn,row.fp],[row.fn,row.tp]],dtype=int)
 ax.imshow(matrix,cmap='Blues')
 for (i,j),v in np.ndenumerate(matrix): ax.text(j,i,f'{v:,}',ha='center',va='center',color='white' if v>matrix.max()*.5 else 'black',fontsize=11)
 ax.set_xticks([0,1],['Safe','Violation']); ax.set_yticks([0,1],['Safe','Violation']); ax.set_xlabel('Predicted'); ax.set_ylabel('Actual'); ax.set_title(title)
fig,axes=plt.subplots(1,2,figsize=(11,5))
for ax,m,label in zip(axes,models,labels): cm(ax,pooled.set_index('model').loc[m],label)
fig.suptitle('Training confusion matrices — violation: slack < 0 ns',fontsize=15)
fig.text(.5,.015,'GNN counts are checkpoint–endpoint evaluations, including repeated endpoints; XGBoost counts are unique training endpoints.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.04,1,.94)); fig.savefig(O/'training_confusion_matrices.png',dpi=180); plt.close(fig)
for m in models:
 fig,axes=plt.subplots(4,4,figsize=(14,13)); table=per[per.model.eq(m)].set_index('design')
 for ax,name in zip(axes.flat,names): cm(ax,table.loc[name],name)
 for ax in list(axes.flat)[13:]: ax.axis('off')
 fig.suptitle('Training confusion matrices: '+labels[models.index(m)],fontsize=16)
 fig.tight_layout(rect=(0,0,1,.96)); fig.savefig(O/(m+'_confusion_matrices_per_design.png'),dpi=160); plt.close(fig)
for p,h in input_hashes.items(): assert sha(p)==h
(O/'completion_audit.json').write_text(json.dumps(dict(seconds=time.monotonic()-start,inputs_unchanged=True,training_performed=False,gnn_checkpoint_count=39,xgboost_rows=19686,gnn_prediction_rows=len(gnn),outputs={p.name:sha(p) for p in O.iterdir() if p.is_file()}),indent=2))
print(pooled.to_string(index=False),flush=True)
print('COMPLETE',O,'seconds',round(time.monotonic()-start,1),flush=True)
