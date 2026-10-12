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
    """Expand direct wire aliases bit-by-bit in flattened Yosys netlists.

    Preserve declared bit order, including ascending buses and escaped names.
    Reject expressions outside this subset rather than silently losing edges.
    """
    identifier = r"(?:\\\S+|[A-Za-z_$][\w$]*)"
    declarations = {}
    declaration_re = re.compile(
        rf"^\s*(?:wire|input|output)\s+(?:\[(\d+):(\d+)\]\s+)?({identifier})\s*;",
        re.M,
    )
    for msb, lsb, name in declaration_re.findall(text):
        declarations[name] = (int(msb), int(lsb)) if msb else None

    def bit(name, index):
        # An escaped Verilog identifier ends at whitespace.
        return f"{name}{' ' if name.startswith(chr(92)) else ''}[{index}]"

    def expand(expr):
        expr = expr.strip()
        if expr.startswith('{') and expr.endswith('}'):
            parts, depth, begin = [], 0, 0
            body = expr[1:-1]
            for i, char in enumerate(body):
                if char == '{':
                    depth += 1
                elif char == '}':
                    depth -= 1
                elif char == ',' and depth == 0:
                    parts.extend(expand(body[begin:i]))
                    begin = i + 1
            return parts + expand(body[begin:])
        decimal = re.fullmatch(r"(\d+)'[dD]([0-9_]+)", expr)
        if decimal:
            width = int(decimal.group(1))
            value = int(decimal.group(2).replace("_", ""))
            digits = format(value, f"0{width}b")[-width:]
            return ["1'b" + digit for digit in digits]
        constant = re.fullmatch(r"(\d+)'([bBhH])([0-9a-fA-FxXzZ]+)", expr)
        if constant:
            width, base, digits = constant.groups()
            if base.lower() == 'h':
                digits = ''.join(c.lower() * 4 if c.lower() in 'xz'
                                 else f'{int(c, 16):04b}' for c in digits)
            elif any(c.lower() not in '01xz' for c in digits):
                raise ValueError(f'Invalid binary constant: {expr}')
            width = int(width)
            pad = digits[0] if digits[0].lower() in 'xz' else '0'
            return ["1'b" + c.lower() for c in digits.rjust(width, pad)[-width:]]
        match = re.fullmatch(
            rf"({identifier})(?:\s*\[(\d+)(?::(\d+))?\])?", expr
        )
        if not match:
            raise ValueError(f'Unsupported alias expression: {expr}')
        name, first, last = match.groups()
        if name not in declarations:
            raise ValueError(f'Undeclared alias signal: {name}')
        if first is not None:
            first = int(first)
            last = int(last) if last is not None else first
        elif declarations[name] is not None:
            first, last = declarations[name]
        else:
            return [name]
        step = 1 if last >= first else -1
        return [bit(name, i) for i in range(first, last + step, step)]

    aliases = []
    for lhs, rhs in re.findall(r'^\s*assign\s+(.+?)\s*=\s*(.+?)\s*;', text, re.M):
        left, right = expand(lhs), expand(rhs)
        if len(left) != len(right):
            raise ValueError(f'Alias width mismatch: {lhs} = {rhs}')
        aliases.extend(zip(left, right))
    return aliases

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
