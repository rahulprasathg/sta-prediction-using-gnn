import sys
import unittest
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from gnn_skip_model import EndpointGraphSAGE


class SkipModelTests(unittest.TestCase):
    def test_register_blocks_upstream_messages_and_gradients_are_finite(self):
        torch.manual_seed(42)
        model=EndpointGraphSAGE(input_dim=4)
        x=torch.randn(3,4)
        args=dict(edge_index=torch.tensor([[0,1],[1,2]]),
                  register_mask=torch.tensor([False,True,False]),
                  endpoint_indices=torch.tensor([2]),endpoint_constraints=torch.zeros(1,3))
        original=model(x=x,**args)
        changed=x.clone()
        changed[0]+=20
        torch.testing.assert_close(original,model(x=changed,**args),rtol=0,atol=0)
        original.square().sum().backward()
        self.assertTrue(all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters()))

    def test_head_receives_original_endpoint_embedding(self):
        model=EndpointGraphSAGE(input_dim=4)
        x=torch.randn(3,4)
        captured=[]
        handle=model.head.register_forward_pre_hook(lambda _,inputs: captured.append(inputs[0].detach()))
        model(x,torch.tensor([[0,1],[1,2]]),torch.tensor([False,True,False]),torch.tensor([2]),torch.zeros(1,3))
        handle.remove()
        torch.testing.assert_close(captured[0][:,64:128],torch.relu(model.input_projection(x))[2:3])


if __name__=='__main__':
    unittest.main()
