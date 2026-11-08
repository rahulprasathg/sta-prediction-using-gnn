"""Fixed schedule boundaries and restart equivalence; run directly with Python."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from train_gnn_late_decay import learning_rate

def test_schedule():
    full = [learning_rate(epoch) for epoch in range(1, 201)]
    assert full[:150] == [.001] * 150
    assert abs(full[-1] - .0001) < 1e-12
    assert all(a >= b for a, b in zip(full, full[1:]))
    for checkpoint_epoch in range(20, 200, 20):
        assert full[checkpoint_epoch:] == [learning_rate(e) for e in range(checkpoint_epoch + 1, 201)]
    for invalid in (0, 201):
        try:
            learning_rate(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid epoch accepted')

if __name__ == '__main__':
    test_schedule()
    print('Schedule checks passed')

