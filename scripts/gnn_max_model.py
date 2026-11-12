"""Feature-skip GraphSAGE with maximum incoming-message aggregation."""
from torch_geometric.nn.aggr import MaxAggregation
from gnn_skip_model import EndpointGraphSAGE as SkipGraphSAGE


class EndpointGraphSAGE(SkipGraphSAGE):
    def __init__(self, input_dim, constraint_dim=5, hidden_dim=64, num_layers=3):
        super().__init__(input_dim, constraint_dim, hidden_dim, num_layers)
        # Preserve initialization and register-boundary handling from the baseline.
        for convolution in self.convolutions:
            convolution.aggr = "max"
            convolution.aggr_module = MaxAggregation()
