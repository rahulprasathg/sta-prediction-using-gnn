"""Training-only scaled, label-independent path inputs for standalone GraphSAGE."""
import numpy as np
import torch
from sklearn.preprocessing import StandardScaler
from gnn_data import EXPECTED_SHA, load_graphs
from gnn_data import fit_preprocessing as base_fit, tensorize as base_tensorize

def path_features(graph):
    """Longest upstream path proxies in unitless gate/load units, cut at registers."""
    from collections import deque
    import re
    edges = graph['edges']
    cells = [row[graph['categorical_names'].index('cell_type')] for row in graph['node_categories']]
    size = len(cells)
    registers = np.zeros(size, dtype=bool)
    registers[graph['register_indices']] = True
    successors = [[] for _ in cells]
    degree = np.zeros(size, dtype=int)
    fanout = np.zeros(size, dtype=int)
    for source, dest in edges:
        fanout[source] += 1
        if not registers[dest]:
            successors[source].append(dest)
            degree[dest] += 1
    strength = np.array([int(suffix) if suffix.isdigit() else 1 for suffix in (cell.rsplit('_X', 1)[-1] for cell in cells)])
    cost = np.column_stack([np.log1p(fanout / strength), np.ones(size) + fanout / strength])
    arrival = np.zeros_like(cost)
    queue = deque(np.flatnonzero(degree == 0))
    seen = 0
    while queue:
        source = queue.popleft()
        seen += 1
        message = arrival[source] + cost[source]
        for dest in successors[source]:
            arrival[dest] = np.maximum(arrival[dest], message)
            degree[dest] -= 1
            if degree[dest] == 0:
                queue.append(dest)
    assert seen == size
    # Capture incoming paths at registers after computing all launch messages.
    captured = arrival.copy()
    for source, dest in edges:
        if registers[dest]:
            captured[dest] = np.maximum(captured[dest], arrival[source] + cost[source])
    return captured[graph['endpoint_indices']].astype(np.float32)


def fit_preprocessing(graphs, train_designs):
    prep = base_fit(graphs, train_designs)
    prep['path_scaler'] = StandardScaler().fit(np.concatenate([path_features(graphs[n]) for n in train_designs]))
    return prep

def tensorize(graph, prep):
    batch = base_tensorize(graph, prep)
    paths = prep['path_scaler'].transform(path_features(graph)).astype(np.float32)
    assert np.isfinite(paths).all()
    batch['inputs']['endpoint_constraints'] = torch.cat([batch['inputs']['endpoint_constraints'], torch.from_numpy(paths)], dim=1)
    return batch
