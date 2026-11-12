"""Verify explicit downloaded-file manifests without invoking training."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,default=Path('outputs/gpu_collaboration_manifest.json'));a=p.parse_args()
m=json.loads(a.manifest.read_text());root=Path(__file__).resolve().parents[1];count=0
for r in m['files']+m['completed_model_artifacts']:
 path=(root/r['path']).resolve();path.relative_to(root)
 assert path.stat().st_size==r['bytes'],str(path)
 assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'],str(path)
 count+=1
print('VERIFIED',count,'manifest files')
