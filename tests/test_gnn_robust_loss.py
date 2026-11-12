import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import unittest
import torch
from gnn_robust_loss import timing_huber

class RobustLossTests(unittest.TestCase):
    def test_physical_units_and_bounded_gradient(self):
        for scale in [.2, 2.]:
            physical = torch.tensor([-.3,-.1,-.05,0.,.05,.1,.3],dtype=torch.float64,requires_grad=True)
            loss = timing_huber(physical/scale,scale)*scale**2
            expected = torch.tensor([.05,.01,.0025,0.,.0025,.01,.05],dtype=torch.float64)
            torch.testing.assert_close(loss,expected)
            loss.sum().backward()
            torch.testing.assert_close(physical.grad,torch.tensor([-.2,-.2,-.1,0.,.1,.2,.2],dtype=torch.float64))
    def test_invalid_scale(self):
        for scale in [0,-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):
                timing_huber(torch.ones(1),scale)
if __name__=='__main__': unittest.main()
