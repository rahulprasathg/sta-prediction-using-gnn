import argparse
import csv

import networkx as nx

from build_endpoint_graph import build_endpoint_graph
from extract_structural_features import FLOPS, extract_features
from parse_netlist import OUTPUT_PINS, build_nets, parse_aliases, parse_cells
from pathlib import Path


CONE_FEATURES = [
    "upstream_data_fanout_max",
    "upstream_total_fanout_max",
]


def full_upstream_fanout(graph, original):
    registers = {
        node for node, attributes in graph.nodes(data=True)
        if attributes["cell_type"] in FLOPS
    }

    # Treat registers as launch sources for propagation.
    # Their input cones are evaluated separately below.
    propagation = graph.copy()
    propagation.remove_edges_from([
        (source, target)
        for source, target in graph.edges()
        if target in registers
    ])
    if not nx.is_directed_acyclic_graph(propagation):
        raise ValueError("Combinational cycle in upstream propagation")

    inclusive_data = {}
    inclusive_total = {}

    for node in nx.topological_sort(propagation):
        parents = list(propagation.predecessors(node))
        inclusive_data[node] = max(
            [graph.out_degree(node)]
            + [inclusive_data[parent] for parent in parents]
        )
        inclusive_total[node] = max(
            [original.out_degree(node)]
            + [inclusive_total[parent] for parent in parents]
        )

    # Exclude the endpoint itself; include its upstream launch registers.
    result = {}
    for node in graph:
        parents = list(graph.predecessors(node))
        result[node] = {
            "upstream_data_fanout_max": max(
                (inclusive_data[parent] for parent in parents),
                default=0,
            ),
            "upstream_total_fanout_max": max(
                (inclusive_total[parent] for parent in parents),
                default=0,
            ),
        }
    return result


def extract_v3(netlist):
    rows = extract_features(netlist)
    text = netlist.read_text()
    cells = parse_cells(text)
    aliases = parse_aliases(text)
    original = build_endpoint_graph(str(netlist))

    graph = nx.DiGraph()
    graph.add_nodes_from(original.nodes(data=True))
    graph.add_edges_from(
        (source, target)
        for source, target in original.edges()
        if original.nodes[target].get("node_type") == "output"
    )

    data_cells = []
    for cell in cells:
        pins = cell["pins"]
        if cell["type"] in FLOPS:
            pins = {
                pin: net for pin, net in pins.items()
                if pin in OUTPUT_PINS or pin == "D"
            }
        data_cells.append({**cell, "pins": pins})

    drivers, loads = build_nets(data_cells, aliases)
    for net, sources in drivers.items():
        for source in sources:
            for target in loads.get(net, []):
                graph.add_edge(source, target)

    if not set(graph.edges()).issubset(set(original.edges())):
        raise ValueError("Unexpected data connections")

    upstream = full_upstream_fanout(graph, original)
    for row in rows:
        row.update(upstream[row["node"]])
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("design_dir", type=Path)
    args = parser.parse_args()

    rows = extract_v3(args.design_dir / "netlist.v")
    if not rows:
        raise ValueError("No feature rows")

    output = args.design_dir / "structural_features_v3.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("Nodes with features:", len(rows))
    print("Saved:", output)


if __name__ == "__main__":
    main()