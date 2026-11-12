"""GraphSAGE with original endpoint embedding retained at the prediction head."""
import torch
from torch import nn
from gnn_model import EndpointGraphSAGE as BaseGraphSAGE


class EndpointGraphSAGE(BaseGraphSAGE):
    def __init__(self, input_dim, constraint_dim=3, hidden_dim=64, num_layers=3):
        super().__init__(input_dim, constraint_dim, hidden_dim, num_layers)
        self.head=nn.Sequential(nn.Linear(2*hidden_dim+constraint_dim,hidden_dim),
                                nn.LeakyReLU(negative_slope=0.01),nn.Linear(hidden_dim,1))

    def forward(self,x,edge_index,register_mask,endpoint_indices,endpoint_constraints):
        initial=torch.nn.functional.leaky_relu(self.input_projection(x))
        hidden=initial
        for convolution in self.convolutions:
            senders=torch.where(register_mask[:,None],initial,hidden)
            hidden=torch.nn.functional.leaky_relu(convolution((senders,hidden),edge_index))
        combined=torch.cat([hidden[endpoint_indices],initial[endpoint_indices],endpoint_constraints],dim=1)
        return self.head(combined).squeeze(-1)

