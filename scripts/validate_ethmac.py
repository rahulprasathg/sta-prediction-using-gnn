import collections
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys

root = Path('/home/rahul/fyp')
sys.path.insert(0, str(root / 'scripts'))
import networkx as nx
from parse_netlist import parse_aliases

# Check bit ordering independently of the production netlists.
assert parse_aliases('wire [0:2] a;\nwire [2:0] b;\nassign a = b;') == [
    ('a[0]', 'b[2]'), ('a[1]', 'b[1]'), ('a[2]', 'b[0]')]
assert parse_aliases('wire [1:0] a;\nwire x;\nwire y;\nassign a = {x, y};') == [
    ('a[1]', 'x'), ('a[0]', 'y')]
assert parse_aliases('wire [1:0] a;\nwire [3:0] b;\nassign a = b[2:1];') == [
    ('a[1]', 'b[2]'), ('a[0]', 'b[1]')]
assert parse_aliases('wire [1:0] a;\nwire [1:0] \\rx.data ;\nassign a = \\rx.data ;') == [
    ('a[1]', '\\rx.data [1]'), ('a[0]', '\\rx.data [0]')]
assert parse_aliases("wire [1:0] a;\nassign a = 2'b10;") == [
    ('a[1]', "1'b1"), ('a[0]', "1'b0")]
for bad in ['wire [1:0] a;\nwire b;\nassign a = b;',
            'wire a;\nwire b;\nassign a = ~b;']:
    try:
        parse_aliases(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('Unsupported assignment was accepted')

summaries = {}
for design in ['ethmac']:
    directory = root / 'designs' / design
    oracle_path = Path('/tmp') / f'{design}-connectivity.json'
    command = ('read_liberty -lib /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib; '
               f'read_verilog {directory}/netlist.v; hierarchy -top eth_top; '
               f'write_json {oracle_path}')
    run = subprocess.run(['yosys', '-Q', '-T', '-p', command], text=True, capture_output=True)
    if run.returncode:
        raise RuntimeError(run.stdout[-2000:] + run.stderr[-2000:])
    top = json.loads(oracle_path.read_text())['modules']['eth_top']
    graph_path = Path('/tmp/gcd-regression.json') if design == 'gcd' else directory / 'labeled_graph.json'
    data = json.loads(graph_path.read_text())
    graph = nx.node_link_graph(data)
    cells = top['cells']
    expected_nodes = set(cells)
    drivers, loads = collections.defaultdict(set), collections.defaultdict(set)
    output_pins = set()
    for name, cell in cells.items():
        assert name in graph, name
        assert graph.nodes[name]['cell_type'] == cell['type']
        for pin, bits in cell['connections'].items():
            direction = cell['port_directions'][pin]
            assert direction in ['input', 'output']
            if direction == 'output':
                output_pins.add(pin)
            for bit in bits:
                if isinstance(bit, int):
                    (drivers if direction == 'output' else loads)[bit].add(name)
    assert output_pins <= {'Z', 'ZN', 'Q', 'QN'}, output_pins
    assert all(len(sources) == 1 for sources in drivers.values())
    expected_edges = {(d, l) for bit, sources in drivers.items()
                      for d in sources for l in loads.get(bit, [])}
    input_bits, output_nodes = set(), set()
    constant_output_nodes = set()
    for name, port in top['ports'].items():
        if port['direction'] == 'input':
            input_bits.update(bit for bit in port['bits'] if isinstance(bit, int))
        elif port['direction'] == 'output':
            for i, bit in enumerate(port['bits']):
                index = len(port['bits']) - 1 - i if port.get('upto') else i
                label = name if len(port['bits']) == 1 and not port.get('offset') else f"{name}[{index + port.get('offset', 0)}]"
                node = 'port:' + label
                expected_nodes.add(node)
                if isinstance(bit, str):
                    assert bit in {'0', '1'}, (label, bit)
                    constant_output_nodes.add(node)
                    assert graph.nodes[node]['constant_value'] == bit
                    assert graph.in_degree(node) == 0
                else:
                    sources = drivers[bit]
                    assert len(sources) == 1, (label, sources)
                    output_nodes.add(node)
                    expected_edges.update(
                        (source, node) for source in sources
                    )
    assert set(loads) - set(drivers) <= input_bits
    assert set(graph) == expected_nodes
    assert set(graph.edges) == expected_edges, {
        'missing': list(expected_edges - set(graph.edges))[:10],
        'extra': list(set(graph.edges) - expected_edges)[:10]}
    assert set(nx.isolates(graph)) == constant_output_nodes
    flops = {name for name, cell in cells.items() if cell['type'].startswith('DFF')}
    assert {cells[name]['type'] for name in flops} <= {'DFF_X1', 'DFFR_X1', 'DFFS_X1'}
    combinational = graph.copy()
    combinational.remove_edges_from([(u, v) for u, v in graph.edges if u in flops])
    assert nx.is_directed_acyclic_graph(combinational)
    labeled = {name for name, attrs in graph.nodes(data=True) if attrs['is_endpoint']}
    expected_labels = flops | output_nodes
    missing_labels = expected_labels - labeled
    extra_labels = labeled - expected_labels
    print("Expected labels:", len(expected_labels))
    print("Actual labels:", len(labeled))
    print("Missing register labels:", len(missing_labels & flops))
    print("Missing output labels:", len(missing_labels & output_nodes))
    print("Missing nodes:", sorted(missing_labels))
    print("Unexpected labels:", sorted(extra_labels))
    clock_names = {tuple(top['ports'][name]['bits']): name
    for name in ('wb_clk_i', 'mtx_clk_pad_i', 'mrx_clk_pad_i')
    }
    def trace_data_sources(node):
        pending = list(cells[node]['connections']['D'])
        visited = set()
        launch_registers = set()
        external_inputs = set()

        while pending:
            bit = pending.pop()
            if bit in visited:
                continue
            visited.add(bit)

            if isinstance(bit, str):
                assert bit in {'0', '1'}, (node, bit)
                continue

            sources = drivers.get(bit, set())
            if not sources:
                ports = {
                    name for name, port in top['ports'].items()
                    if port['direction'] == 'input' and bit in port['bits']
                }
                assert ports, ("Unexplained undriven bit", node, bit)
                external_inputs.update(ports)

            for source in sources:
                if source in flops:
                    launch_registers.add(source)
                else:
                    source_cell = cells[source]
                    for pin, bits in source_cell['connections'].items():
                        if source_cell['port_directions'][pin] == 'input':
                            pending.extend(bits)

        return launch_registers, external_inputs

    for node in ('_105808_', '_109384_', '_111310_', '_111312_'):
        launches, inputs = trace_data_sources(node)
        launch_clocks = {
            clock_names.get(tuple(cells[src]['connections']['CK']), 'UNKNOWN')
            for src in launches
        }
        print("Traced:", node,
              "capture:", clock_names[tuple(cells[node]['connections']['CK'])],
              "launch clocks:", sorted(launch_clocks),
              "external inputs:", sorted(inputs))
    # Every missing label must be explained by an asynchronous crossing.
    assert not extra_labels, ("Unexpected labels", sorted(extra_labels))
    assert not (missing_labels & output_nodes), "Missing output labels"

    cdc_excluded = set()
    for node in sorted(missing_labels):
        assert node in flops, ("Missing non-register label", node)
        launches, inputs = trace_data_sources(node)
        assert launches, ("No register launch source", node)
        assert not inputs, ("Unexplained external input path", node, inputs)

        capture_clock = clock_names[tuple(cells[node]['connections']['CK'])]
        for source in launches:
            launch_clock = clock_names[
                tuple(cells[source]['connections']['CK'])
            ]
            assert launch_clock != capture_clock, (
                "Missing label despite a same-clock path", node, source
            )

        cdc_excluded.add(node)

    assert labeled == (flops - cdc_excluded) | output_nodes
    print("Verified asynchronous-crossing exclusions:", len(cdc_excluded))
    checks = json.loads((directory / 'endpoint_checks.json').read_text())['checks']
    async_checks = [
    check for check in checks
    if check['type'] == 'check'
    and check.get('path_group') == 'asynchronous'
    and check['endpoint'].endswith(('/SN', '/RN'))
    ]
    checks = [check for check in checks if check not in async_checks]
    print("Labeled nodes:", len(labeled))
    print("Checks after filtering:", len(checks))
    print("Asynchronous checks excluded:", len(async_checks))
    print("Remaining check categories:", collections.Counter(
        (
            check['type'],
            check.get('path_group'),
            check['endpoint'].rsplit('/', 1)[-1]
            if '/' in check['endpoint'] else 'output',
        )
        for check in checks
    ))
    assert len(checks) == len(labeled)
    checked_edges = 0
    for check in checks:
        node = 'port:' + check['endpoint'] if check['type'] == 'output_delay' else check['endpoint'].rsplit('/', 1)[0]
        assert graph.nodes[node]['endpoint'] == check['endpoint']
        slack = check['slack'] * 1e9
        assert math.isfinite(slack)
        assert math.isclose(slack, graph.nodes[node]['slack_ns'], abs_tol=1e-10)
        calculated = check['required_time'] - check['data_arrival_time']
        assert math.isclose(
            calculated,
            check['slack'],
            rel_tol=0,
            abs_tol=1.1e-11,  # 11 ps allowance for exported-value rounding
        ), (check['endpoint'], calculated, check['slack'])
        path = []
        for item in check['source_path']:
            instance = item['instance']
            current = instance if instance else 'port:' + item['pin']
            if current in graph and (not path or current != path[-1]):
                path.append(current)
        for edge in zip(path, path[1:]):
            assert graph.has_edge(*edge), edge
            checked_edges += 1
    if design == 'gcd':
        old = nx.node_link_graph(json.loads((directory / 'labeled_graph.json').read_text()))
        assert dict(old.nodes(data=True)) == dict(graph.nodes(data=True))
        assert set(old.edges) == set(graph.edges)
    slacks = [graph.nodes[node]['slack_ns'] for node in labeled]
    summary = dict(design=design, cells=len(cells), cell_types=dict(collections.Counter(c['type'] for c in cells.values())),
                   nodes=len(graph), edges=graph.number_of_edges(), register_endpoints=len(flops),
                   output_endpoints=len(output_nodes), labels=len(labeled), slack_min_ns=min(slacks),
                   slack_max_ns=max(slacks), sta_path_edges_checked=checked_edges,
                   yosys_connectivity_match=True, endpoint_coverage_complete=True,
                   isolated_nodes=len(list(nx.isolates(graph))),
                   constant_outputs=len(constant_output_nodes),
                   skipped_async_checks=len(async_checks),
                   combinational_acyclic=True)
    summary.update(
        labeled_register_endpoints=len(labeled & flops),
        cdc_excluded_registers=sorted(cdc_excluded),
        endpoint_coverage_scope="Data endpoints under the configured timing exceptions",
    )
    summaries[design] = summary
    if design == 'ethmac':
        (directory / 'validation_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
        with (directory / 'endpoint_labels.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['endpoint', 'endpoint_kind', 'graph_node', 'slack_ns'])
            for node in sorted(labeled):
                attrs = graph.nodes[node]
                writer.writerow([attrs['endpoint'], attrs['endpoint_kind'], node, attrs['slack_ns']])
print(json.dumps(summaries, indent=2))
