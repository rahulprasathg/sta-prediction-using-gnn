import sys
sys.path.insert(0, 'scripts')
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from build_graph import build_graph

G = build_graph(sys.argv[1])

# critical path copied from the OpenSTA report
path = ["_774_", "_614_", "_615_", "_616_", "_618_", "_619_", "_621_", "_622_",
        "_624_", "_626_", "_628_", "_629_", "_631_", "_632_", "_634_", "_635_",
        "_636_", "_639_"]

missing = [(a, b) for a, b in zip(path, path[1:]) if not G.has_edge(a, b)]
print("path cells in graph:", all(n in G for n in path))
print("missing edges on STA critical path:", missing)

# layout: x = logic depth (flop outputs cut), y = spread within each depth
H = G.copy()
for n, t in G.nodes(data="cell_type"):
    if t == "DFF_X1":
        H.remove_edges_from(list(H.out_edges(n)))
pos = {}
gens = list(nx.topological_generations(H))
print("logic depth levels:", len(gens))
for x, gen in enumerate(gens):
    for i, n in enumerate(sorted(gen)):
        pos[n] = (x, -i)

colors = []
for n, t in G.nodes(data="cell_type"):
    colors.append("orange" if n in path else ("red" if t == "DFF_X1" else "steelblue"))

plt.figure(figsize=(26, 12))
nx.draw_networkx_edges(G, pos, alpha=0.15, arrows=False)
path_edges = list(zip(path, path[1:]))
nx.draw_networkx_edges(G, pos, edgelist=path_edges, edge_color="orange", width=2, arrows=False)
nx.draw_networkx_nodes(G, pos, node_color=colors, node_size=40)
plt.title("gcd gate-level graph: red = flip-flops, orange = STA critical path")
plt.axis("off")
plt.savefig("docs/gcd_graph.png", dpi=120, bbox_inches="tight")
print("saved docs/gcd_graph.png")
