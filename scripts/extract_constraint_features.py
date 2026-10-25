import argparse
import csv
from fnmatch import fnmatchcase
from pathlib import Path

from build_endpoint_graph import build_endpoint_graph
from extract_structural_features import FLOPS
from parse_netlist import parse_aliases, parse_cells, UnionFind


def configuration(name):
    if name == "ethmac":
        clocks = {
            "wb_clk_i": 25.0,
            "mtx_clk_pad_i": 40.0,
            "mrx_clk_pad_i": 40.0,
        }
        output_groups = {
            "wb_clk_i": [
                "wb_dat_o*", "wb_err_o", "wb_ack_o",
                "m_wb_adr_o*", "m_wb_sel_o*", "m_wb_we_o",
                "m_wb_dat_o*", "m_wb_cyc_o", "m_wb_stb_o",
                "int_o", "mdc_pad_o", "md_pad_o", "md_padoe_o",
            ],
            "mtx_clk_pad_i": [
                "mtxd_pad_o*", "mtxen_pad_o", "mtxerr_pad_o",
            ],
        }
        return clocks, output_groups, 1.0, 1.0

    if name == "fifo":
        return (
            {"wclk": 4.0, "rclk": 4.0},
            {"wclk": ["wfull"], "rclk": ["rdata*", "rempty"]},
            0.4,
            0.4,
        )

    single_clock = {
        "gcd": ("clk", 2.0, 0.4),
        "uart": ("clk", 2.0, 0.4),
        "spi": ("clk", 2.0, 0.4),
        "dynamic_node": ("clk", 2.0, 0.4),
        "aes": ("clk", 1.55, 0.31),
        "jpeg": ("clk", 10.0, 0.2),
        "s298": ("blif_clk_net", 2.0, 0.4),
        "s344": ("blif_clk_net", 2.0, 0.4),
        "s386": ("blif_clk_net", 2.0, 0.4),
        "s400": ("blif_clk_net", 2.0, 0.4),
        "s510": ("blif_clk_net", 2.0, 0.4),
    }
    clock, period, delay = single_clock[name]
    return {clock: period}, {clock: ["*"]}, delay, delay


def extract_constraints(folder, netlist=None):
    clocks, output_groups, input_delay, output_delay = configuration(folder.name)
    netlist = Path(netlist) if netlist is not None else folder / "netlist.v"
    text = netlist.read_text()
    cells = {cell["name"]: cell for cell in parse_cells(text)}
    graph = build_endpoint_graph(str(netlist))

    uf = UnionFind()
    for left, right in parse_aliases(text):
        uf.union(left, right)

    # Clock ports can reach CK through inserted non-inverting buffers.
    buffer_inputs = {}
    for cell in cells.values():
        if cell['type'].split('_X')[0] in {'BUF', 'CLKBUF'}:
            output = cell['pins'].get('Z')
            source = cell['pins'].get('A')
            if output is not None and source is not None:
                net = uf.find(output)
                if net in buffer_inputs:
                    raise ValueError(f"Multiple clock-buffer drivers: {net}")
                buffer_inputs[net] = uf.find(source)

    def clock_origin(net):
        if net is None:
            return None
        net = uf.find(net)
        visited = set()
        while net in buffer_inputs:
            if net in visited:
                raise ValueError('Clock-buffer cycle')
            visited.add(net)
            net = buffer_inputs[net]
        return net

    rows = []
    for node, attributes in sorted(graph.nodes(data=True)):
        is_output = attributes.get("node_type") == "output"

        if is_output:
            port = node.removeprefix("port:")
            matches = [
                clock for clock, patterns in output_groups.items()
                if any(fnmatchcase(port, pattern) for pattern in patterns)
            ]
        elif attributes["cell_type"] in FLOPS:
            clock_net = cells[node]["pins"].get("CK")
            matches = [
                clock for clock in clocks
                if clock_net is not None
                and clock_origin(clock_net) == uf.find(clock)
            ]
        else:
            continue

        if len(matches) != 1:
            raise ValueError(
                f"{folder.name}/{node}: expected one clock, got {matches}"
            )

        clock = matches[0]
        rows.append({
            "node": node,
            "endpoint_clock": clock,
            "clock_period_ns": clocks[clock],
            "configured_input_delay_ns": input_delay,
            "endpoint_output_delay_ns": output_delay if is_output else 0.0,
        })

    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("design_dir", type=Path)
    args = parser.parse_args()

    rows = extract_constraints(args.design_dir)
    if not rows:
        raise ValueError("No register or output nodes found")

    output = args.design_dir / "constraint_features.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print("Register/output nodes with metadata:", len(rows))
    print("Saved:", output)


if __name__ == "__main__":
    main()