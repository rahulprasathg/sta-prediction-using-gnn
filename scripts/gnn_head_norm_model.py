"""One added change to head dropout: per-endpoint head LayerNorm."""
from torch import nn
from gnn_head_dropout_model import EndpointGraphSAGE as HeadDropout
class EndpointGraphSAGE(HeadDropout):
    def __init__(self,input_dim,constraint_dim=3,hidden_dim=64,num_layers=3):
        super().__init__(input_dim,constraint_dim,hidden_dim,num_layers)
        self.head=nn.Sequential(self.head[0],nn.LayerNorm(hidden_dim,eps=1e-5,elementwise_affine=True),self.head[1],self.head[2],self.head[3])
