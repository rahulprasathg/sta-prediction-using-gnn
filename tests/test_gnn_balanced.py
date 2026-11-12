"""The equal-design objective must not weight a design by endpoint count."""
import ast
from pathlib import Path
import torch


def test_runner_loss_is_invariant_to_repeated_endpoints():
    source = Path(__file__).resolve().parents[1] / 'scripts/train_gnn_balanced.py'
    tree = ast.parse(source.read_text())
    assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == 'loss' for t in n.targets))
    expression = compile(ast.Expression(assignment.value), str(source), 'eval')
    def objective(error):
        return eval(expression, {'error': error, 'batches': [None, None]})
    first = torch.tensor([1., 3.], requires_grad=True)
    repeated = first.detach().repeat(7).requires_grad_()
    torch.testing.assert_close(objective(first), objective(repeated))
    objective(first).backward()
    objective(repeated).backward()
    torch.testing.assert_close(first.grad, repeated.grad.reshape(7, 2).sum(0))

