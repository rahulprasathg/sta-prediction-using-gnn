"""Restore exact archived result bytes; never overwrite differing local files."""
from pathlib import Path
import gzip, hashlib, json, os, tempfile
ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def main():
    entries=json.loads((ROOT/'results/repair_archive_manifest.json').read_text())['files']
    for item in entries:
        target=(ROOT/item['path']).resolve(); archive=(ROOT/item['archive']).resolve()
        assert target.is_relative_to(ROOT) and archive.is_relative_to(ROOT)
        if target.exists():
            assert sha(target)==item['sha256'], f'Local file differs: {target}'
            continue
        target.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=target.parent,prefix='.restore-')
        temp=Path(name)
        try:
            with os.fdopen(fd,'wb') as dest,gzip.open(archive,'rb') as src:
                while block:=src.read(1024*1024): dest.write(block)
            assert temp.stat().st_size==item['bytes'] and sha(temp)==item['sha256']
            # Atomic creation refuses to replace a concurrently created destination.
            os.link(temp,target)
        finally: temp.unlink(missing_ok=True)
    print(f'PASS: {len(entries)} archived artifacts restored or verified')
if __name__=='__main__': main()
