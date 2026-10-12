import argparse
import json
import math
from pathlib import Path

import networkx as nx
from build_endpoint_graph import build_endpoint_graph

parser = argparse.ArgumentParser()
parser.add_argument("netlist")
parser.add_argument("checks")
parser.add_argument("output")
args = parser.parse_args()

G = build_endpoint_graph(args.netlist)
with open(args.checks) as f:
    checks = json.load(f)["checks"]

if not checks:
    raise ValueError("STA report contains no checks")

for node in G:
    G.nodes[node]["is_endpoint"] = False

seen = set()
for check in checks:
    endpoint = check["endpoint"]
        # Exclude asynchronous set/reset checks from data-slack targets.
    if (
        check["type"] == "check"
        and check.get("path_group") == "asynchronous"
        and endpoint.endswith(("/SN", "/RN"))
    ):
        continue
    if check["path_type"] != "max":
        raise ValueError(f"Expected setup/max check: {endpoint}")

    if check["type"] == "output_delay":
        node = "port:" + endpoint
        kind = "output"
    elif check["type"] == "check" and endpoint.endswith("/D"):
        node = endpoint.rsplit("/", 1)[0]
        kind = "register"
    else:
        raise ValueError(f"Unsupported endpoint check: {endpoint}")

    if node not in G:
        raise ValueError(f"Endpoint missing from graph: {endpoint}")
    if node in seen:
        raise ValueError(f"Multiple labels map to node: {node}")

    slack = float(check["slack"]) * 1e9
    if not math.isfinite(slack):
        raise ValueError(f"Non-finite slack: {endpoint}")

    seen.add(node)
    G.nodes[node].update(
        is_endpoint=True,
        endpoint=endpoint,
        endpoint_kind=kind,
        slack_ns=slack,
    )

G.graph.update(
    slack_unit="ns",
    analysis="max",
    netlist_source=str(Path(args.netlist)),
    checks_source=str(Path(args.checks)),
)

with open(args.output, "w") as f:
    json.dump(nx.node_link_data(G), f, indent=2, allow_nan=False)

print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())
print("Labeled endpoints:", len(seen))
print("Saved:", args.output)
