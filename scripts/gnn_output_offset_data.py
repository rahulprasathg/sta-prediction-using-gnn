"""Separate the known output-delay constraint from the learned residual."""
import numpy as np
import torch
from gnn_path_data import EXPECTED_SHA, fit_preprocessing, load_graphs
from gnn_path_data import tensorize as path_tensorize


def tensorize(graph, preprocessing):
    batch = path_tensorize(graph, preprocessing)
    column = graph["constraint_names"].index("endpoint_output_delay_ns")
    output_delay = np.asarray(graph["endpoint_constraints"], dtype=np.float64)[:, column]
    if not np.isfinite(output_delay).all():
        raise ValueError("Nonfinite output-delay constraint")
    batch["slack_reference_ns"] = batch["clock_period_ns"] - output_delay
    batch["target_residual"] = torch.tensor(
        batch["slack_reference_ns"] - batch["slack_ns"], dtype=torch.float32
    )
    return batch
