import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from gnn_output_offset_data import tensorize


class OutputOffsetTests(unittest.TestCase):
    def test_known_offset_reconstruction_and_register_zero_offset(self):
        graph = {"constraint_names": ["endpoint_output_delay_ns"],
                 "endpoint_constraints": [[0.2], [0.0]]}
        inputs = {"x": torch.ones(2, 1)}
        batch = {"inputs": inputs, "clock_period_ns": np.array([1., 1.]),
                 "slack_ns": np.array([0.5, 0.6])}
        with patch("gnn_output_offset_data.path_tensorize", return_value=batch):
            result = tensorize(graph, {})
        np.testing.assert_allclose(result["target_residual"], [0.3, 0.4], atol=1e-7)
        np.testing.assert_allclose(result["slack_reference_ns"] - result["target_residual"].numpy(),
                                   result["slack_ns"], atol=1e-7)
        self.assertIs(result["inputs"], inputs)
        np.testing.assert_array_equal(result["clock_period_ns"], [1., 1.])

    def test_nonfinite_offset_is_rejected(self):
        graph = {"constraint_names": ["endpoint_output_delay_ns"],
                 "endpoint_constraints": [[float("nan")]]}
        with patch("gnn_output_offset_data.path_tensorize", return_value={}):
            with self.assertRaises(ValueError):
                tensorize(graph, {})


if __name__ == "__main__":
    unittest.main()
