from pathlib import Path
import gzip, hashlib, json, subprocess

R=Path('/home/rahul/fyp')
BASE=R/'results/external_validation_v1'
ARCHIVE=BASE/'artifact_archives_v1'
assert not ARCHIVE.exists()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
tracked=set(subprocess.check_output(['git','ls-files','-z'],cwd=R).decode().split('\0'))
files=[p for p in BASE.rglob('*') if p.is_file() and p.stat().st_size>20*1024**2 and str(p.relative_to(R)) not in tracked]
ARCHIVE.mkdir()
records=[]
for p in sorted(files):
    relative=p.relative_to(BASE)
    target=ARCHIVE/Path(str(relative)+'.gz')
    target.parent.mkdir(parents=True,exist_ok=True)
    with p.open('rb') as src, target.open('wb') as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,compresslevel=6,mtime=0) as dst:
            for block in iter(lambda:src.read(1024*1024),b''):dst.write(block)
    parts=[]
    if target.stat().st_size>45*1024**2:
        with target.open('rb') as src:
            i=0
            while block:=src.read(32*1024**2):
                part=Path(str(target)+f'.part{i:03d}')
                part.write_bytes(block);parts.append(part);i+=1
        target.unlink()
    else:parts=[target]
    records.append({'original':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p),
                    'parts':[{'path':str(a.relative_to(R)),'sha256':sha(a)} for a in parts]})
    print('Archived',relative,flush=True)
(ARCHIVE/'manifest.json').write_text(json.dumps({'format':'Concatenate parts in order, then gzip-decompress; verify original SHA256','files':records},indent=2)+'\n')
with (R/'.gitignore').open('a') as f:
    f.write('\n# Losslessly archived external validation artifacts; originals remain local.\n')
    for record in records:f.write('/'+record['original']+'\n')
print('ARCHIVED',len(records),'FILES',flush=True)
