"""Single ablation: 10% dropout after the LeakyReLU prediction-head activation."""
from torch import nn
from gnn_leaky_model import EndpointGraphSAGE as LeakyGraphSAGE
class EndpointGraphSAGE(LeakyGraphSAGE):
    def __init__(self,input_dim,constraint_dim=3,hidden_dim=64,num_layers=3):
        super().__init__(input_dim,constraint_dim,hidden_dim,num_layers)
        # Reuse the initialized modules: same parameters, dimensions and initial
        # weights as LeakyReLU L1. Dropout is active only during training.
        self.head=nn.Sequential(self.head[0],self.head[1],nn.Dropout(p=0.10),self.head[2])
