"""Restore byte-exact validation artifacts archived for Git transport."""
from pathlib import Path
import gzip, hashlib, json, tempfile, shutil
R=Path(__file__).resolve().parents[2]
manifest=R/'results/external_validation_v1/artifact_archives_v1/manifest.json'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
for item in json.loads(manifest.read_text())['files']:
    target=(R/item['original']).resolve()
    assert target.is_relative_to(R.resolve())
    if target.exists():
        assert sha(target)==item['sha256'], str(target)
        continue
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        compressed=Path(tmp)/'combined.gz'
        with compressed.open('wb') as dst:
            for part in item['parts']:
                path=R/part['path']
                assert sha(path)==part['sha256'], str(path)
                with path.open('rb') as src:shutil.copyfileobj(src,dst)
        restored=Path(tmp)/'restored'
        with gzip.open(compressed,'rb') as src, restored.open('wb') as dst:
            shutil.copyfileobj(src,dst)
        assert restored.stat().st_size==item['bytes']
        assert sha(restored)==item['sha256'], str(target)
        restored.replace(target)
    print('Restored',item['original'])
print('All archived validation artifacts verified/restored.')
