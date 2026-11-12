"""Supplementary plots from frozen six-circuit predictions; no model changes."""
from pathlib import Path
import hashlib, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[2]
source=R/"results/external_validation_v1/joint_scoring_v1/endpoint_results.csv"
out=source.parent/"r2_median_v1"
out.mkdir(exist_ok=False)
df=pd.read_csv(source)
order=["fresh_divider16","fresh_cordic8","fma32","rv32im","router5","fft64"]
names=["Divider","CORDIC","FMA32","RV32IM","Router","FFT64"]
models=["xgboost","gnn_ensemble"]
rows=[]
for design in order+["ALL_SIX"]:
 for model in models:
  g=df[df.model.eq(model)]
  if design!="ALL_SIX": g=g[g.design.eq(design)]
  y=g.slack_ns.to_numpy(); pred=g.predicted_slack_ns.to_numpy()
  assert len(y) and np.isfinite(y).all() and np.isfinite(pred).all()
  err=pred-y; ae=np.abs(err); ss=np.sum((y-y.mean())**2)
  actual=y<0; predicted=pred<0
  tp=int(np.sum(actual & predicted)); fp=int(np.sum(~actual & predicted)); fn=int(np.sum(actual & ~predicted))
  den=2*tp+fp+fn
  rows.append(dict(design=design,model=model,endpoints=len(y),r2=1-np.sum(err**2)/ss if ss>0 else np.nan,mae_ns=np.mean(ae),median_absolute_error_ns=np.median(ae),p95_absolute_error_ns=np.quantile(ae,.95),f1=2*tp/den if den else np.nan,tp=tp,fp=fp,fn=fn))
metrics=pd.DataFrame(rows)[["design","model","endpoints","r2","median_absolute_error_ns"]]
metrics.to_csv(out/"metrics.csv",index=False)
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,"figure.facecolor":"white","axes.titleweight":"bold"})
specs=[("r2","R² — coefficient of determination","R² (higher is better)"),("median_absolute_error_ns","Median absolute error (MedAE)","Median absolute error in ns (lower is better)")]
colors=["#167DAD","#E28743"]
def draw(ax,key,title,ylabel):
 x=np.arange(6); width=.36
 for j,model in enumerate(models):
  vals=metrics[metrics.model.eq(model)].set_index("design").loc[order,key].to_numpy()
  bars=ax.bar(x+(j-.5)*width,np.nan_to_num(vals,nan=0),width,color=colors[j],label=["XGBoost","GNN ensemble"][j],zorder=3)
  for b,v in zip(bars,vals):
   if np.isnan(v): ax.annotate("N/A",(b.get_x()+b.get_width()/2,0),xytext=(0,5),textcoords="offset points",ha="center",fontsize=9,color=colors[j])
   else: ax.annotate(f"{v:.4f}",(b.get_x()+b.get_width()/2,v),xytext=(0,4 if v>=0 else -12),textcoords="offset points",ha="center",fontsize=7)
 ax.set_xticks(x,names); ax.set_title(title,pad=16); ax.set_ylabel(ylabel)
 ax.grid(axis="y",alpha=.2,zorder=0); ax.axhline(0,color="#666666",lw=.7)
 ax.legend(loc="upper center",bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,fontsize=9)
 lo,hi=ax.get_ylim(); ax.set_ylim(min(0,lo)*1.15,max(hi,0.01)*1.20)
 if key=="f1": ax.set_ylim(0,1.27)
for key,title,label in specs:
 fig,ax=plt.subplots(figsize=(11,5.7)); draw(ax,key,title,label)
 fig.text(.5,.025,"Frozen predictions • Six validation circuits • All eligible endpoints included",ha="center",fontsize=9,color="#555555")
 fig.tight_layout(rect=(0,.055,1,1)); fig.savefig(out/(key+".png"),dpi=200); plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(16,5.8))
for ax,(key,title,label) in zip(axes.flat,specs): draw(ax,key,title,label)
fig.suptitle("Six-circuit validation: XGBoost and GNN ensemble",fontsize=20,fontweight="bold")
fig.text(.5,.015,"All eligible endpoints included. Metrics computed from frozen predictions and OpenSTA references.",ha="center",fontsize=11)
fig.tight_layout(rect=(0,.04,1,.96)); fig.savefig(out/"r2_median_comparison.png",dpi=180); plt.close(fig)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(out/"audit.json").write_text(json.dumps({"source":str(source),"source_sha256":sha(source),"script_sha256":sha(Path(__file__)),"scope":"Supplementary post-evaluation analysis; frozen predictions unchanged","p95_method":"numpy quantile, linear interpolation","positive_class":"slack_ns < 0","f1_undefined":"NaN when 2TP+FP+FN is zero","outputs":{p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name != "audit.json"}},indent=2)+chr(10))
print(metrics.to_string(index=False))
print("SAVED:",out)
