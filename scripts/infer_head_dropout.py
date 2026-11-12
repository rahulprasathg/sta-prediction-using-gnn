"""Portable inference with published LeakyReLU weights and fitted preprocessing."""
import argparse,json
from pathlib import Path
import joblib,numpy as np,torch
from gnn_output_offset_data import load_graphs,tensorize
from gnn_head_dropout_model import EndpointGraphSAGE
from gpu_runtime import move

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--model-dir',type=Path,required=True);ap.add_argument('--design',required=True);ap.add_argument('--device',choices=['cpu','cuda'],default='cpu');ap.add_argument('--limit',type=int,default=3);a=ap.parse_args();torch.set_num_threads(4)
 if a.device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
 torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
 saved=torch.load(a.model_dir/'model.pt',map_location='cpu',weights_only=True)
 model=EndpointGraphSAGE(**saved['architecture']).to(a.device);model.load_state_dict(saved['state_dict']);model.eval()
 batch=tensorize(load_graphs()[a.design],joblib.load(a.model_dir/'preprocessing.joblib'))
 with torch.inference_mode():pred=batch['slack_reference_ns']-(model(**move(batch['inputs'],a.device)).cpu().numpy()*saved['target_scale']+saved['target_center'])
 assert np.isfinite(pred).all()
 print(json.dumps([dict(design=a.design,node=n,predicted_slack_ns=float(v)) for n,v in list(zip(batch['endpoint_names'],pred))[:a.limit]],indent=2))
if __name__=='__main__':main()
