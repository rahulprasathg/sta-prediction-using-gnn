"""Build a hash-locked Windows CPython 3.12 environment from audited wheels."""
import argparse,email,hashlib,json,re,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--wheelhouse',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1]
normalize=lambda n:re.sub(r'[-_.]+','-',n).lower()
expected={normalize(k):v for k,v in [line.strip().split('==') for line in (root/'requirements-gpu-lock.txt').read_text().splitlines() if '==' in line and not line.startswith('#')]}
found={};records=[]
for wheel in sorted(a.wheelhouse.glob('*.whl')):
 with zipfile.ZipFile(wheel) as z:
  metadata=email.message_from_bytes(z.read(next(n for n in z.namelist() if n.endswith('.dist-info/METADATA'))))
 name,version=metadata['Name'],metadata['Version']
 if expected.get(normalize(name))!=version:continue
 with wheel.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
 found[normalize(name)]=name+'=='+version+' --hash=sha256:'+digest
 records.append(dict(package=name,version=version,filename=wheel.name,sha256=digest,bytes=wheel.stat().st_size))
assert set(found)==set(expected),(set(expected)-set(found))
(root/'requirements-gpu-hashed.txt').write_text('# Windows x64 / CPython 3.12.13; complete transitive lock.\n--extra-index-url https://download.pytorch.org/whl/cu126\n--require-hashes\n'+'\n'.join(found[n] for n in sorted(found))+'\n')
(root/'outputs/gpu_wheel_manifest.json').write_text(json.dumps(dict(platform='Windows x64',python='3.12.13',wheels=records,download='pip download --only-binary=:all: -r requirements-gpu-hashed.txt -d WHEELHOUSE; then pip install --no-index --find-links WHEELHOUSE -r requirements-gpu-hashed.txt'),indent=2)+'\n')
print('HASH-LOCKED',len(found),'packages')
