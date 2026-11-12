"""Finish a running validation batch with a checked comparison and local report."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/gnn_validated_v2'


def status(state, **extra):
    p = OUT / 'execution_status.json'
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(state=state, **extra), indent=2)+'\n')
    tmp.replace(p)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pid', type=int, required=True)
    args = parser.parse_args()
    command = Path(f'/proc/{args.pid}/cmdline')
    OUT.mkdir(exist_ok=True)
    start = time.monotonic()
    status('training', pid=args.pid)
    while command.exists():
        try:
            text = command.read_bytes()
        except FileNotFoundError:
            break
        if b'train_gnn_validated.py' not in text:
            break
        if time.monotonic()-start > 6*3600:
            raise RuntimeError('Six-hour monitoring limit reached; inspect training process')
        time.sleep(10)
    status('auditing')
    with (OUT/'audit.log').open('w') as handle:
        subprocess.run([sys.executable, str(ROOT/'scripts/summarize_gnn_validated.py')],
                       cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, check=True)
    report = json.loads((OUT/'comparison/summary.json').read_text())
    means = report['aggregate_mean']
    stds = report['aggregate_sample_sd']
    lines = ['# GNN validation-based training-duration results', '',
             'Automated experiment started 2026-10-30. Baseline commit: c88ac56.', '',
             'All 39 new refits were audited against the same 19,686 endpoint labels.',
             'Each epoch count was selected using three inner whole-design folds,',
             'with eight training and four validation designs per inner fold.',
             'Outer-held-out labels were excluded from epoch selection.', '',
             '| Model | Macro MAE (ns) | Pooled MAE (ns) | Pooled RMSE (ns) |',
             '|---|---:|---:|---:|']
    for name in ('gnn_v1','gnn_v2','xgboost'):
        vals = [f'{means[name][key]:.6f}' +
                (f' +/- {stds[name][key]:.6f}' if name != 'xgboost' else '')
                for key in ('macro_mae_ns','pooled_mae_ns','pooled_rmse_ns')]
        lines.append('| '+name+' | '+' | '.join(vals)+' |')
    lines += ['', 'GNN values are mean +/- sample SD over seeds 42, 43 and 44.',
              'The fixed XGBoost baseline was reused; its repeated rows are not independent runs.', '',
              '## Selected epochs', '']
    lines += [f'- {d}: {e}' for d,e in report['selected_epochs'].items()]
    lines += ['', '## Interpretation', '']
    for metric in ('macro_mae_ns','pooled_mae_ns','pooled_rmse_ns'):
        delta = means['gnn_v2'][metric]-means['gnn_v1'][metric]
        lines.append(f'- {metric}: v2 minus v1 = {delta:+.6f} ns (negative is better).')
    lines += ['', '## Limits and reproducibility', '',
              '- Results remain exploratory because previous outer-design results were inspected.',
              '- Architecture, target, learning rate and endpoint weighting were held fixed.',
              '- Selection used seed 42; all three refit seeds are reported without best-seed selection.',
              '- Training tensors were cached on GPU; runtime is not directly comparable to v1.',
              '- No new inference-speed or violation-detection claim is made.',
              '- CUDA deterministic algorithms were not enforced.',
              '- Protocol: docs/GNN_VALIDATION_V2.md.',
              '- Artifacts: results/gnn_validated_v2/.',
              '- Reproduce with scripts/train_gnn_validated.py and scripts/summarize_gnn_validated.py.',
              '- Existing v1 and XGBoost results were preserved.', '']
    (ROOT/'docs/GNN_VALIDATION_V2_RESULTS.md').write_text('\n'.join(lines))
    entry = ('\n## 2026-10-30 experiment - GNN validation-based duration\n\n'
             '- Completed 13 outer folds with 3 inner folds each, then 39 local-GPU refits.\n'
             '- Verified prediction/label alignment and saved-checkpoint predictions.\n'
             '- Results and limitations: docs/GNN_VALIDATION_V2_RESULTS.md.\n'
             f'- GNN v2 macro MAE: {means["gnn_v2"]["macro_mae_ns"]:.6f} ns; '
             f'pooled MAE: {means["gnn_v2"]["pooled_mae_ns"]:.6f} ns.\n'
             '- Experimental files are not yet committed or pushed.\n')
    for name in ('PROGRESS.md','DAILY_LOG.md'):
        p = ROOT/'docs'/name
        existing = p.read_text()
        if '2026-10-30 experiment - GNN validation-based duration' not in existing:
            p.write_text(existing.rstrip()+'\n'+entry)
    subprocess.run(['git','diff','--check'],cwd=ROOT,check=True)
    status('complete', report='docs/GNN_VALIDATION_V2_RESULTS.md',
           summary='results/gnn_validated_v2/comparison/summary.json', committed=False)
    print('PASS: full experiment audited and documentation updated', flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        status('failed', error=str(exc))
        raise
