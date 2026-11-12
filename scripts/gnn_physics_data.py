"""Label-free pin timing inputs and a physical baseline for neural correction.

Uses the frozen feature cache from main 4585f1e. No tree predictions, STA
reports, per-design calibration, or held-out labels enter model inputs.
"""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler
from gnn_path_data import EXPECTED_SHA
from gnn_path_data import load_graphs as structural_graphs
from gnn_path_data import fit_preprocessing as structural_preprocessing
from gnn_path_data import tensorize as structural_tensorize

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data/pin_timing_v1/label_free_features.csv'
FEATURE_SHA = '29d2f7c830b493fea64131e13dc1e2dc5e8301f6297aef342bdd555bd4be10ff'
NAMES = ['pin_arrival_rise_ns', 'pin_arrival_fall_ns', 'pin_slew_rise_ns',
         'pin_slew_fall_ns', 'pin_setup_rise_ns', 'pin_setup_fall_ns',
         'pin_physical_residual_ns', 'pin_output_budget_ns']

def load_graphs():
    if hashlib.sha256(CACHE.read_bytes()).hexdigest() != FEATURE_SHA:
        raise ValueError('Physical feature cache changed')
    graphs = structural_graphs()
    frame = pd.read_csv(CACHE)
    if frame.columns.tolist() != ['design', 'node', *NAMES]:
        raise ValueError('Unexpected physical feature columns')
    if frame.duplicated(['design', 'node']).any():
        raise ValueError('Duplicate physical feature key')
    keys = {(n, g['node_ids'][i]) for n,g in graphs.items() for i in g['endpoint_indices']}
    if set(zip(frame.design, frame.node)) != keys:
        raise ValueError('Physical feature coverage mismatch')
    for name, graph in graphs.items():
        ids = [graph['node_ids'][i] for i in graph['endpoint_indices']]
        values = frame[frame.design == name].set_index('node').loc[ids, NAMES].to_numpy(dtype=np.float32)
        if not np.isfinite(values).all():
            raise ValueError('Nonfinite physical features')
        graph['pin_timing_features'] = values
    return graphs

def fit_preprocessing(graphs, train_designs):
    prep = structural_preprocessing(graphs, train_designs)
    values = np.concatenate([graphs[n]['pin_timing_features'] for n in prep['train_designs']])
    prep['pin_timing_scaler'] = StandardScaler().fit(values)
    prep['pin_timing_names'] = NAMES.copy()
    prep['pin_timing_sha256'] = FEATURE_SHA
    return prep

def tensorize(graph, preprocessing):
    if preprocessing['pin_timing_names'] != NAMES or preprocessing['pin_timing_sha256'] != FEATURE_SHA:
        raise ValueError('Physical preprocessing schema mismatch')
    batch = structural_tensorize(graph, preprocessing)
    values = np.asarray(graph['pin_timing_features'], dtype=np.float32)
    physical = values[:, NAMES.index('pin_physical_residual_ns')].astype(np.float64)
    features = preprocessing['pin_timing_scaler'].transform(values).astype(np.float32)
    if not np.isfinite(features).all():
        raise ValueError('Nonfinite transformed physical features')
    batch['inputs']['endpoint_constraints'] = torch.cat([
        batch['inputs']['endpoint_constraints'], torch.from_numpy(features)], dim=1)
    # Physical residual already includes output delay, setup and uncertainty.
    # Subtracting the previous output-delay offset here would count it twice.
    batch['slack_reference_ns'] = batch['clock_period_ns'] - physical
    batch['target_residual'] = torch.tensor(batch['slack_reference_ns'] - batch['slack_ns'], dtype=torch.float32)
    return batch
