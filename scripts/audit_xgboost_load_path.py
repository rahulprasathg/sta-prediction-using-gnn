"""Read-only audit of pinned standalone load-path predictions against repaired labels."""
import hashlib
import argparse
import io
import json
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path('/home/rahul/fyp')
REF = 'fe71b728940dc58a780dace0583abb31bee2e6e8'
EXPECTED = '7f0b9bfd232057b30d9335d3e0c6c2986a765c983fc875b459f49ae847a9c46c'

def blob(path):
    if INPUTS is not None:
        return (INPUTS/Path(path).name).read_bytes()
    return subprocess.check_output(['git', 'show', f'{REF}:{path}'], cwd=ROOT)

def main():
    raw = (ROOT/'data/repaired_v1/endpoints.csv').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED
    labels = pd.read_csv(io.BytesIO(raw))
    print('FEATURE_COLUMNS', list(labels.columns))
    assert len(labels) == 19686 and not labels.duplicated(['design','node']).any()
    frames = []
    for design, truth in labels.groupby('design'):
        pred = pd.read_csv(io.BytesIO(blob(f'results/load_path_blend_v1/{design}_predictions.csv')))
        assert len(pred) == len(truth)
        frame = truth.merge(pred[['design','node','slack_ns','load_path_tree']], on=['design','node'], validate='one_to_one', suffixes=('','_saved'))
        assert len(frame) == len(truth)
        np.testing.assert_allclose(frame.slack_ns, frame.slack_ns_saved, rtol=0, atol=1e-9)
        assert np.isfinite(frame.load_path_tree).all()
        frame['error'] = frame.load_path_tree - frame.slack_ns
        frame['abs_error'] = frame.error.abs()
        frame['hit'] = frame.abs_error <= .1
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    def summary(group):
        return pd.Series(dict(endpoints=len(group), hits=int(group.hit.sum()), misses=int((~group.hit).sum()), within_100ps_pct=100*group.hit.mean(), mae_ns=group.abs_error.mean(), bias_ns=group.error.mean()))
    print('OVERALL', summary(data).to_json())
    print('DESIGNS\n', data.groupby('design').apply(summary, include_groups=False).sort_values('misses',ascending=False).to_string())
    for col in ['node_kind','cell_type','logic_depth','driver_data_fanout_max']:
        if col in data:
            print('GROUP', col)
            print(data.groupby(col).apply(summary, include_groups=False).sort_values('misses',ascending=False).head(15).to_string())
    print('ERROR_BANDS', pd.cut(data.abs_error, [-1,.1,.2,.5,1,float('inf')]).value_counts(sort=False).to_string())
    reported = next(r for r in json.loads(blob('results/load_path_blend_v1/results.json')) if r['model'] == 'load_path_tree')
    np.testing.assert_allclose(100*data.hit.mean(), reported['within_100ps_percent'], rtol=0, atol=1e-9)
    np.testing.assert_allclose(data.abs_error.mean(), reported['mae_ns'], rtol=0, atol=1e-9)
    print('DESIGN_KIND\n', data.groupby(['design','node_kind']).apply(summary, include_groups=False).sort_values('misses',ascending=False).head(12).to_string())
    print('EXTRA_HITS_REQUIRED', int(np.ceil(.9*len(data)))-int(data.hit.sum()))
    print('PASS: independently aligned and scored all 19686 saved standalone predictions; no training or checkpoint replay performed')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo-root', type=Path, default=ROOT)
    parser.add_argument('--predictions-dir', type=Path)
    args = parser.parse_args()
    ROOT = args.repo_root
    INPUTS = args.predictions_dir
    main()

