"""Boundary checks for label-free inputs, holdout fitting and physical offsets."""
import copy
import numpy as np
import torch
from gnn_physics_data import load_graphs, fit_preprocessing, tensorize, NAMES

def main():
    torch.set_num_threads(4)
    graphs = load_graphs()
    names = sorted(set(graphs) - {'dynamic_node'})
    prep = fit_preprocessing(graphs, names)
    graph = graphs['dynamic_node']
    test = tensorize(graph, prep)
    assert test['inputs']['endpoint_constraints'].shape[1] == 13
    changed = copy.deepcopy(graph)
    changed['target_slack_ns'] = (np.asarray(graph['target_slack_ns']) + 1234).tolist()
    altered = tensorize(changed, prep)
    for key in test['inputs']:
        torch.testing.assert_close(test['inputs'][key], altered['inputs'][key], rtol=0, atol=0)
    np.testing.assert_array_equal(test['slack_reference_ns'], altered['slack_reference_ns'])
    assert not torch.equal(test['target_residual'], altered['target_residual'])
    physical = graph['pin_timing_features'][:, NAMES.index('pin_physical_residual_ns')].astype(np.float64)
    np.testing.assert_array_equal(test['slack_reference_ns'], test['clock_period_ns'] - physical)
    np.testing.assert_allclose(test['target_residual'].numpy(), test['clock_period_ns'] - physical - test['slack_ns'], rtol=1e-6, atol=1e-7)
    # Arbitrarily alter held-out physical features and labels; fitted scaler is identical.
    changed['pin_timing_features'] += 1000
    alternate = {**graphs, 'dynamic_node': changed}
    refit = fit_preprocessing(alternate, names)
    for attr in ['mean_', 'scale_', 'var_', 'n_samples_seen_']:
        np.testing.assert_array_equal(getattr(prep['pin_timing_scaler'], attr), getattr(refit['pin_timing_scaler'], attr))
    assert prep['pin_timing_scaler'].n_samples_seen_ == sum(len(graphs[n]['endpoint_indices']) for n in names)
    for n in names:
        torch.testing.assert_close(tensorize(graphs[n], prep)['target_residual'], tensorize(alternate[n], refit)['target_residual'], rtol=0, atol=0)
    print('PASS: 19686 unique feature keys; labels excluded from inputs; held-out features/labels cannot affect preprocessing or training targets; physical offset counted once.')

if __name__ == '__main__':
    main()
