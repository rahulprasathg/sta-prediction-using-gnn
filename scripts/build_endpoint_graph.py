import re
import sys
from build_graph import build_graph
from parse_netlist import parse_cells, parse_aliases, build_nets, UnionFind

def build_endpoint_graph(path):
    G = build_graph(path)
    with open(path) as f:
        text = f.read()

    aliases = parse_aliases(text)
    drivers, _ = build_nets(parse_cells(text), aliases)
    uf = UnionFind()
    for a, b in aliases:
        uf.union(a, b)

    # Supports the scalar and bus output declarations used by gcd.
    declarations = re.findall(
        r"^\s*output\s+(?:\[(\d+):(\d+)\]\s+)?(\w+)\s*;",
        text, re.M
    )
    for msb, lsb, name in declarations:
        ports = (
            [f"{name}[{i}]" for i in range(
                min(int(msb), int(lsb)), max(int(msb), int(lsb)) + 1
            )]
            if msb else [name]
        )
        for port in ports:
            sources = set(drivers.get(uf.find(port), []))
            if len(sources) != 1:
                raise ValueError(f"{port}: expected one driver, got {sources}")
            node = "port:" + port
            G.add_node(node, cell_type="OUTPUT_PORT", node_type="output")
            G.add_edge(next(iter(sources)), node)

    return G

if __name__ == "__main__":
    G = build_endpoint_graph(sys.argv[1])
    outputs = [
        n for n, t in G.nodes(data="cell_type") if t == "OUTPUT_PORT"
    ]
    print("nodes:", G.number_of_nodes())
    print("edges:", G.number_of_edges())
    print("output nodes:", len(outputs))
    print("all outputs have one incoming edge:",
          all(G.in_degree(n) == 1 for n in outputs))
