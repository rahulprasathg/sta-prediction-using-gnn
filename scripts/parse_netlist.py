import re
import sys
from collections import defaultdict

OUTPUT_PINS = {"Z", "ZN", "Q", "QN"}

def parse_cells(text):
    inst_re = re.compile(r'^\s*([A-Z0-9]+_X\d+)\s+(\S+)\s*\((.*?)\);', re.M | re.S)
    pin_re = re.compile(r'\.(\w+)\(\s*([^)]*?)\s*\)')
    cells = []
    for ctype, name, body in inst_re.findall(text):
        pins = {p: n.strip() for p, n in pin_re.findall(body)}
        cells.append({"type": ctype, "name": name, "pins": pins})
    return cells

def parse_aliases(text):
    return [(a.strip(), b.strip())
            for a, b in re.findall(r'^\s*assign\s+(.+?)\s*=\s*(.+?)\s*;', text, re.M)]

class UnionFind:
    def __init__(self):
        self.parent = {}
    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x
    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)

def build_nets(cells, aliases):
    uf = UnionFind()
    for a, b in aliases:
        uf.union(a, b)
    drivers, loads = defaultdict(list), defaultdict(list)
    for c in cells:
        for pin, net in c["pins"].items():
            n = uf.find(net)
            (drivers if pin in OUTPUT_PINS else loads)[n].append(c["name"])
    return drivers, loads

if __name__ == "__main__":
    text = open(sys.argv[1]).read()
    cells = parse_cells(text)
    aliases = parse_aliases(text)
    drivers, loads = build_nets(cells, aliases)
    all_nets = set(drivers) | set(loads)
    undriven = [n for n in loads if n not in drivers]
    unloaded = [n for n in drivers if n not in loads]
    multi = [n for n in drivers if len(drivers[n]) > 1]
    edges = sum(len(drivers[n]) * len(loads[n]) for n in loads if n in drivers)
    print("cells:", len(cells))
    print("aliases:", len(aliases))
    print("nets (after merging aliases):", len(all_nets))
    print("nets with no driver cell:", len(undriven))
    print("nets with no load cell:", len(unloaded))
    print("nets with >1 driver:", len(multi))
    print("edges (driver cell -> load cell):", edges)
    print("undriven examples:", undriven[:6])
    print("unloaded examples:", unloaded[:6])
