import sys
sys.path.insert(0, 'scripts')
import networkx as nx
from parse_netlist import *

def build_graph(path):
    text = open(path).read()
    cells = parse_cells(text)
    aliases = parse_aliases(text)
    drivers, loads = build_nets(cells, aliases)
    G = nx.DiGraph()
    for c in cells:
        G.add_node(c["name"], cell_type=c["type"])
    for net, drv in drivers.items():
        for d in drv:
            for l in loads.get(net, []):
                G.add_edge(d, l)
    return G

if __name__ == "__main__":
    G = build_graph(sys.argv[1])
    print("nodes:", G.number_of_nodes())
    print("edges:", G.number_of_edges())
    H = G.copy()
    dffs = [n for n, t in G.nodes(data="cell_type") if t == "DFF_X1"]
    for n in dffs:
        H.remove_edges_from(list(H.out_edges(n)))
    print("DFFs:", len(dffs))
    print("acyclic once flop outputs are cut:", nx.is_directed_acyclic_graph(H))
    print("isolated nodes:", len(list(nx.isolates(G))))
