"""Directed GraphSAGE for endpoint residual prediction."""
import torch
from torch import nn
from torch_geometric.nn import SAGEConv


class EndpointGraphSAGE(nn.Module):
    def __init__(
        self,
        input_dim,
        constraint_dim=3,
        hidden_dim=64,
        num_layers=3,
    ):
        super().__init__()
        self.input_projection = nn.Linear(input_dim, hidden_dim)
        self.convolutions = nn.ModuleList([
            SAGEConv(
                (hidden_dim, hidden_dim),
                hidden_dim,
                aggr="mean",
                root_weight=True,
                normalize=False,
            )
            for _ in range(num_layers)
        ])
        self.head = nn.Sequential(
            nn.Linear(hidden_dim + constraint_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(
        self,
        x,
        edge_index,
        register_mask,
        endpoint_indices,
        endpoint_constraints,
    ):
        """
        x: encoded/scaled structural features, [nodes, input_dim].
        edge_index: directed source-to-target edges, [2, edges].
        register_mask: boolean vector, [nodes].
        endpoint_indices: ordered endpoint node indices, [endpoints].
        endpoint_constraints: scaled constraints, [endpoints, 3].

        Returns clock_period_ns - slack_ns predictions, [endpoints].
        Labels are never passed to this method.
        """
        initial = torch.relu(self.input_projection(x))
        hidden = initial

        for convolution in self.convolutions:
            # Launch-register messages exclude their received input-cone
            # embeddings. Gradients still train the initial projection.
            senders = torch.where(
                register_mask[:, None], initial, hidden
            )

            # The second tensor supplies each receiving node's own state.
            # Register endpoints therefore retain their incoming information.
            hidden = torch.relu(
                convolution((senders, hidden), edge_index)
            )

        endpoint_hidden = hidden[endpoint_indices]
        combined = torch.cat(
            [endpoint_hidden, endpoint_constraints], dim=1
        )
        return self.head(combined).squeeze(-1)