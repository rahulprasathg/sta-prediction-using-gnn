import json
import math
from pathlib import Path
from collections import Counter
import networkx as nx
from build_endpoint_graph import build_endpoint_graph

root = Path(__file__).resolve().parents[1]
out = root / "results/electrical_repair/gcd"
checks = json.loads((out / "endpoint_checks.json").read_text())["checks"]
original = json.loads((root / "designs/gcd/endpoint_checks.json").read_text())["checks"]
assert len(checks) == 53
assert Counter(c["endpoint"] for c in checks) == Counter(c["endpoint"] for c in original)
assert len({c["endpoint"] for c in checks}) == 53
G = build_endpoint_graph(out / "post_repair.v")
expected = {n + "/D" for n, t in G.nodes(data="cell_type") if t.startswith("DFF")}
expected |= {n[5:] for n, t in G.nodes(data="cell_type") if t == "OUTPUT_PORT"}
assert {c["endpoint"] for c in checks} == expected
for c in checks:
    assert c["path_type"] == "max" and math.isfinite(float(c["slack"]))
    nodes = []
    for point in c["source_path"]:
        n = point["instance"] or "port:" + point["pin"]
        if n in G and (not nodes or nodes[-1] != n):
            nodes.append(n)
    assert all(G.has_edge(a, b) for a, b in zip(nodes, nodes[1:])), c["endpoint"]
H = G.copy()
for n, t in G.nodes(data="cell_type"):
    if t.startswith("DFF"):
        H.remove_edges_from(list(H.out_edges(n)))
assert nx.is_directed_acyclic_graph(H)
for source, copy in [(root / "designs/gcd/netlist.v", out / "original_netlist.v"), (root / "designs/gcd/constraint.sdc", out / "constraint.sdc")]:
    assert source.read_bytes() == copy.read_bytes()
assert "Equivalence successfully proven!" in (out / "equivalence.log").read_text()
assert not (out / "post_repair_electrical.rpt").read_text().strip()
log = (out / "validation_sta.log").read_text()
assert "Error" not in log and "Warning" not in log
report = dict(endpoints=len(checks), register_endpoints=sum(c["endpoint"].endswith("/D") for c in checks), output_endpoints=sum(c["type"] == "output_delay" for c in checks), nodes=len(G), edges=G.number_of_edges(), endpoint_identity_preserved=True, reported_path_edges_present=True, combinational_acyclic=True, originals_preserved=True, equivalence_proven=True)
(out / "validation_summary.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
