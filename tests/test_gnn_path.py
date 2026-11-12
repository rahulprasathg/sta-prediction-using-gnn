import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import unittest
import numpy as np
from gnn_path_data import path_features

class PathTests(unittest.TestCase):
    def test_capture_does_not_propagate_through_register(self):
        g=dict(categorical_names=['cell_type'],node_categories=[['BUF_X1']]*4,
               edges=[[0,1],[1,2],[2,3]],register_indices=[2],endpoint_indices=[2,3])
        got=path_features(g)
        np.testing.assert_allclose(got[:,1],[4,2])
        g['target_slack_ns']=[999,-999]
        np.testing.assert_array_equal(got,path_features(g))
    def test_drive_strength_changes_load_proxy(self):
        g=dict(categorical_names=['cell_type'],node_categories=[['BUF_X2'],['OUT']],
               edges=[[0,1]],register_indices=[],endpoint_indices=[1])
        np.testing.assert_allclose(path_features(g),[[np.log1p(.5),1.5]])
if __name__=='__main__': unittest.main()
