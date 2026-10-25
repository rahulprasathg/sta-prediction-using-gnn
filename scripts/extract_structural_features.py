import argparse
import csv
from pathlib import Path

import networkx as nx

from build_endpoint_graph import build_endpoint_graph
from parse_netlist import OUTPUT_PINS, build_nets, parse_aliases, parse_cells

FLOPS = {f"{family}_X{strength}" for family in ("DFF", "DFFR", "DFFS") for strength in (1, 2)}
CELL_FAMILIES = [
    "BUF", "CLKBUF",
    "AND2", "AND3", "AND4",
    "AOI211", "AOI21", "AOI221", "AOI222", "AOI22",
    "DFF", "DFFR", "DFFS",
    "INV", "MUX2",
    "NAND2", "NAND3", "NAND4",
    "NOR2", "NOR3", "NOR4",
    "OAI211", "OAI21", "OAI221", "OAI222", "OAI22", "OAI33",
    "OR2", "OR3", "OR4", "XNOR2", "XOR2",
]

NEIGHBOUR_FEATURES = [
    "driver_data_fanout_max",
    "driver_total_fanout_max",
    "upstream_2hop_node_count",
] + [f"upstream_2hop_{family}_count" for family in CELL_FAMILIES]


def neighbourhood_features(graph, original, node):
    drivers = set(graph.predecessors(node))
    result = {
        "driver_data_fanout_max": max(
            (graph.out_degree(driver) for driver in drivers), default=0
        ),
        "driver_total_fanout_max": max(
            (original.out_degree(driver) for driver in drivers), default=0
        ),
    }
    counts = {family: 0 for family in CELL_FAMILIES}
    visited = set()
    frontier = drivers

    for _ in range(2):
        current = frontier - visited
        visited.update(current)
        next_frontier = set()

        for upstream in current:
            cell_type = graph.nodes[upstream]["cell_type"]
            family = cell_type.rsplit("_X", 1)[0]
            if family not in counts:
                raise ValueError(f"Unsupported upstream cell: {cell_type}")
            counts[family] += 1

            # Count launch registers, but do not enter their input logic.
            if cell_type not in FLOPS:
                next_frontier.update(graph.predecessors(upstream))

        frontier = next_frontier

    result["upstream_2hop_node_count"] = len(visited)
    result.update({
        f"upstream_2hop_{family}_count": count
        for family, count in counts.items()
    })
    return result

def extract_features(netlist):
    text = netlist.read_text()
    cells = parse_cells(text)
    aliases = parse_aliases(text)
    cell_by_name = {cell["name"]: cell for cell in cells}

    # Preserve validated nodes and output-port connections.
    original = build_endpoint_graph(str(netlist))
    graph = nx.DiGraph()
    graph.add_nodes_from(original.nodes(data=True))
    graph.add_edges_from(
        (source, target)
        for source, target in original.edges()
        if original.nodes[target].get("node_type") == "output"
    )

    # Keep only D inputs at registers; exclude clock and async-control pins.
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
        raise ValueError("Data graph contains unexpected connections")

    # Register outputs launch new paths. Cut them for depth calculation.
    depth_graph = graph.copy()
    registers = {
        cell["name"] for cell in cells if cell["type"] in FLOPS
    }
    depth_graph.remove_edges_from(
        [(source, target) for source, target in graph.edges()
         if source in registers]
    )
    if not nx.is_directed_acyclic_graph(depth_graph):
        raise ValueError("Combinational cycle remains after register cuts")

    depths = {}
    for node in nx.topological_sort(depth_graph):
        upstream = max(
            (depths[parent] for parent in depth_graph.predecessors(node)),
            default=0,
        )
        is_output = graph.nodes[node].get("node_type") == "output"
        increment = 0 if node in registers or is_output else 1
        depths[node] = upstream + increment

    rows = []
    for node, attributes in sorted(graph.nodes(data=True)):
        is_output = attributes.get("node_type") == "output"
        kind = (
            "output" if is_output else
            "register" if node in registers else "combinational"
        )
        if is_output:
            data_pin_count = graph.in_degree(node)
        else:
            cell = cell_by_name[node]
            data_pin_count = (
                1 if node in registers else
                sum(pin not in OUTPUT_PINS for pin in cell["pins"])
            )

        rows.append({
            "node": node,
            "cell_type": attributes["cell_type"],
            "node_kind": kind,
            "data_input_pin_count": data_pin_count,
            "data_predecessor_count": graph.in_degree(node),
            "data_successor_count": graph.out_degree(node),
            "logic_depth": depths[node],
            "is_constant_output": int("constant_value" in attributes),
            
        })
        rows[-1].update(neighbourhood_features(graph, original, node))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("design_dir", type=Path)
    args = parser.parse_args()

    rows = extract_features(args.design_dir / "netlist.v")
    if not rows:
        raise ValueError("No graph nodes found")

    output = args.design_dir / "structural_features_v2.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("Nodes with features:", len(rows))
    print("Maximum logic depth:", max(row["logic_depth"] for row in rows))
    print("Saved:", output)


if __name__ == "__main__":
    main()