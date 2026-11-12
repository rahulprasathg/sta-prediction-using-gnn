"""Project-local CUDA support. No import-time training or power-setting changes."""
import os, sys, json, random, platform, subprocess, hashlib
from pathlib import Path
from contextlib import contextmanager
import numpy as np
import torch
import psutil
ROOT = Path(__file__).resolve().parents[1]

def move(value, device):
    if torch.is_tensor(value): return value.to(device)
    if isinstance(value, dict): return {k:move(v,device) for k,v in value.items()}
    if isinstance(value, list): return [move(v,device) for v in value]
    if isinstance(value, tuple): return tuple(move(v,device) for v in value)
    return value

def cpu_tree(value): return move(value,'cpu')
def sync(device):
    if str(device).startswith('cuda'): torch.cuda.synchronize()

def rng_save():
    state=np.random.get_state()
    return dict(torch=torch.get_rng_state(), cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [], python=random.getstate(), numpy=[state[0],state[1].tolist(),state[2],state[3],state[4]])

def rng_restore(state):
    torch.set_rng_state(state['torch'])
    if state['cuda']: torch.cuda.set_rng_state_all(state['cuda'])
    random.setstate(state['python'])
    n=state['numpy']; np.random.set_state((n[0],np.array(n[1],dtype=np.uint32),n[2],n[3],n[4]))

def configure(threads):
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.set_float32_matmul_precision('highest')
    # Match CPU protocol's default rather than silently changing the algorithm.
    torch.use_deterministic_algorithms(False)

def environment():
    import importlib.metadata as md
    packages={d.metadata['Name']:d.version for d in md.distributions()}
    return dict(python=platform.python_version(),os=platform.platform(),cpu=platform.processor(),physical_cores=psutil.cpu_count(logical=False),logical_cores=psutil.cpu_count(),ram_total_bytes=psutil.virtual_memory().total,packages=dict(sorted(packages.items())),torch_cuda=torch.version.cuda,
        gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        driver=subprocess.check_output(['nvidia-smi','--query-gpu=driver_version','--format=csv,noheader'],text=True).strip(),
        precision='float32',amp=False,tf32=False,deterministic_algorithms=False,cudnn_benchmark=False,
        determinism_limit='CUDA scatter reductions may be nondeterministic. No bitwise CPU/GPU equivalence is claimed.')

@contextmanager
def exclusive_job():
    import msvcrt
    path=ROOT/'outputs'/'gpu_training.lock'; path.parent.mkdir(exist_ok=True)
    with open(path,'a+b') as handle:
        handle.seek(0)  # Windows byte-range locks may extend past EOF.
        try: msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as e: raise RuntimeError('Another project job holds the training lock') from e
        try:
            own={os.getpid(),*[p.pid for p in psutil.Process().parents()]}
            observed=[]
            for p in psutil.process_iter(['pid','name']):
                if p.pid in own or not (p.info['name'] or '').lower().startswith(('python','py.exe')): continue
                try: cmd=p.cmdline()
                except (psutil.NoSuchProcess,psutil.ZombieProcess): continue
                # Fail closed if Python command lines cannot be inspected.
                observed.append(dict(pid=p.pid,command=cmd))
                if any(token in ' '.join(cmd).lower() for token in ('train_','gnn_','gpu_','experiment')):
                    raise RuntimeError('Potential training job already active: '+str(observed[-1]))
            print('PROCESS_PREFLIGHT '+json.dumps(observed),flush=True)
            memory=psutil.virtual_memory()
            print('RAM_PREFLIGHT '+str(dict(total=memory.total,available=memory.available)),flush=True)
            if memory.available < 2*1024**3: raise RuntimeError('Less than 2 GiB RAM available')
            free=__import__('shutil').disk_usage(ROOT).free
            if free < 10*1024**3: raise RuntimeError('Less than 10 GiB disk free')
            if torch.cuda.is_available():
                free,total=torch.cuda.mem_get_info()
                print('VRAM_PREFLIGHT '+str((free,total)),flush=True)
                if free < 1024**3: raise RuntimeError('Less than 1 GiB VRAM free')
            statuses=[]
            for status_path in sorted((ROOT/'results').glob('gnn_*/status.json')):
                record=json.loads(status_path.read_text())
                statuses.append(dict(path=status_path.relative_to(ROOT).as_posix(),completed_runs=record.get('completed_runs'),planned_runs=record.get('planned_runs'),complete=record.get('complete')))
            print('RESULT_PREFLIGHT '+json.dumps(statuses),flush=True)
            yield
        finally:
            handle.seek(0); msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
